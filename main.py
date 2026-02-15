#!/usr/bin/env python3
"""
Delta Container Protocol (DCP) Engine v0.2
Imutabilitate prin derivare deterministă.
"""

import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFont
import imagehash
import json
import io
import argparse
import sys
from typing import List, Dict, Any, Tuple
import os
from PIL import ImageFont

# ------------------------
# Utilități
# ------------------------
def get_font(style_size, font_name=None):
    size = int(style_size)

    candidates = []

    if font_name:
        candidates.append(font_name)
        if not font_name.lower().endswith(".ttf"):
            candidates.append(font_name + ".ttf")

    # Windows common fonts
    candidates.extend([
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/times.ttf",
        "C:/Windows/Fonts/calibri.ttf",
        "C:/Windows/Fonts/segoeui.ttf"
    ])

    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except:
                pass

    # absolute last fallback
    return ImageFont.load_default()

def compute_phash(pil_img: Image.Image) -> str:
    """Perceptual hash pentru validare integritate."""
    return str(imagehash.phash(pil_img))


def dcs_to_pixel(bbox: List[float], page_w: int, page_h: int) -> Tuple[int, int, int, int]:
    """
    Document Coordinate Space → Pixeli.
    DCS: (0,0) bottom-left, (1,1) top-right.
    PIL: (0,0) top-left.
    """
    x, y, w, h = bbox
    px = int(x * page_w)
    py = int((1 - y - h) * page_h)  # Flip Y
    pw = int(w * page_w)
    ph = int(h * page_h)
    return px, py, pw, ph


# ------------------------
# Core Engine
# ------------------------

def apply_deltas_to_page(img: Image.Image, deltas: List[Dict]) -> Image.Image:
    """Aplică delta-uri pe o singură pagină (PIL Image)."""
    draw = ImageDraw.Draw(img)
    
    # Sortează după timestamp pentru determinism
    for d in sorted(deltas, key=lambda x: x.get("ts", 0)):
        x, y, w, h = dcs_to_pixel(d["bbox"], img.width, img.height)
        
        # Validare pre-imagine (opțional)
        if d.get("pre_phash"):
            region = img.crop((x, y, x + w, y + h))
            if compute_phash(region) != d["pre_phash"]:
                raise ValueError(f"Hash mismatch pentru delta {d.get('id')}")
        
        # Operație: erase sau replace (ambele includ whiteout)
        if d["op"] in ["erase", "replace"]:
            draw.rectangle([(x, y), (x + w, y + h)], fill="white")
        
        if d["op"] == "replace":
            text = d["content"]["value"]
            style = d.get("style", {})
            
            # Calcul dimensiune font (DCS → pixels)
            size = int(style.get("size", 0.03) * img.height)
            font_name = style.get("font")
            
            # Font fallback
            font = get_font(size, font_name)

            # Baseline (0.65 empiric, ajustabil)
            baseline_ratio = style.get("baseline", 0.65)
            baseline_y = y + int(h * baseline_ratio)
            
            draw.text(
                (x, baseline_y),
                text,
                fill=style.get("color", "#000000"),
                font=font
            )
    
    return img


def apply_deltas(pdf_bytes: bytes, delta_doc: Dict) -> List[Image.Image]:
    """
    Procesează întreg PDF-ul. Returnează listă de imagini (una per pagină).
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    
    # Grupează delta-uri după pagină
    deltas_by_page: Dict[int, List] = {}
    for d in delta_doc.get("deltas", []):
        page_num = d.get("page", 0)
        deltas_by_page.setdefault(page_num, []).append(d)
    
    images = []
    for page_num in range(len(doc)):
        page = doc[page_num]
        pix = page.get_pixmap(dpi=150)  # DPI consistent pentru calitate
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        
        if page_num in deltas_by_page:
            img = apply_deltas_to_page(img, deltas_by_page[page_num])
        
        images.append(img)
    
    doc.close()
    return images


# ------------------------
# DCP Container (Writer)
# ------------------------

def save_dcp_container(
    images: List[Image.Image], 
    original_bytes: bytes, 
    delta_doc: Dict, 
    out_path: str
):
    """
    Creează document.dcp.pdf:
    - Conținut vizual: imaginile procesate (flatten)
    - Atașamente: original.pdf + delta.json
    """
    doc = fitz.open()
    
    # Asigură că e listă
    if not isinstance(images, list):
        images = [images]
    
    # Construiește paginile din imagini
    for img in images:
        page = doc.new_page(width=img.width, height=img.height)
        buffer = io.BytesIO()
        img.save(buffer, format="PNG", optimize=True)
        buffer.seek(0)
        page.insert_image(page.rect, stream=buffer.getvalue())
    
    # Atașează originalul (audit trail)
    doc.embfile_add(
        name="original.pdf",
        buffer_=original_bytes,
        filename="original.pdf",
        desc="Sursa imuabilă"
    )
    
    # Atașează delta (rețeta)
    delta_bytes = json.dumps(delta_doc, indent=2, ensure_ascii=False).encode("utf-8")
    doc.embfile_add(
        name="delta.json",
        buffer_=delta_bytes,
        filename="delta.json",
        desc="Delta Ledger v1.0"
    )
    
    # Metadate DCP
    doc.set_metadata({
        "title": delta_doc.get("meta", {}).get("title", "DCP Document"),
        "subject": f"DCP v{delta_doc.get('spec', '1.0')}",
        "creator": "Delta Engine v0.2",
        "keywords": "DCP, delta, imutable, audit"
    })
    
    # PDF/A-3 compatibilitate (inițială, fără strict validation)
    doc.save(out_path, deflate=True)
    doc.close()


# ------------------------
# DCP Reader (Inverse Pipeline)
# ------------------------

def load_dcp_container(dcp_path: str) -> Tuple[bytes, Dict]:
    """Extrage original.pdf și delta.json din container."""
    doc = fitz.open(dcp_path)
    try:
        if "original.pdf" not in doc.embfile_names():
            raise ValueError("Container invalid: lipsește original.pdf")
        if "delta.json" not in doc.embfile_names():
            raise ValueError("Container invalid: lipsește delta.json")
        
        original = doc.embfile_get("original.pdf")
        delta_bytes = doc.embfile_get("delta.json")
        delta_doc = json.loads(delta_bytes.decode("utf-8"))
        
        return original, delta_doc
    finally:
        doc.close()


def regenerate_from_dcp(dcp_path: str, output_path: str):
    """Regenerează imaginea/i din container DCP."""
    original, delta = load_dcp_container(dcp_path)
    images = apply_deltas(original, delta)
    
    if len(images) == 1:
        # Salvare ca PNG pentru single page
        images[0].save(output_path, "PNG")
    else:
        # Multi-page: salvare ca PDF sau serie PNG
        if output_path.endswith(".pdf"):
            images[0].save(
                output_path, "PDF", 
                resolution=150.0,
                save_all=True, 
                append_images=images[1:]
            )
        else:
            # Salvare pagini individuale: output_001.png, etc.
            import os
            base, ext = os.path.splitext(output_path)
            for i, img in enumerate(images):
                img.save(f"{base}_{i:03d}{ext or '.png'}")
    
    return images


# ------------------------
# CLI Interface
# ------------------------

def main():
    parser = argparse.ArgumentParser(
        description="DCP Engine - Editare PDF fără editarea PDF-ului",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemple:
  Creare:  python main.py -i input.pdf -d delta.json -o document.dcp.pdf
  Regen:   python main.py --regenerate -i document.dcp.pdf -o output.png
        """
    )
    
    parser.add_argument("-i", "--input", help="Input file (PDF sau DCP)")
    parser.add_argument("-d", "--delta", help="Delta JSON (doar pentru creare)")
    parser.add_argument("-o", "--output", default="output.png", help="Output file")
    parser.add_argument("--regenerate", action="store_true", 
                        help="Mod regenerare din DCP")
    
    args = parser.parse_args()
    
    if not args.input:
        parser.print_help()
        sys.exit(1)
    
    try:
        if args.regenerate:
            # Mod DCP Reader
            print(f"Regenerare din {args.input}...")
            regenerate_from_dcp(args.input, args.output)
            print(f"✓ Salvat: {args.output}")
            
            # Validare round-trip (opțional)
            original, _ = load_dcp_container(args.input)
            # Aici se poate compara hash-ul originalului extras cu un expected
        else:
            # Mod Creare
            if not args.delta:
                print("Eroare: necesar --delta pentru mod creare")
                sys.exit(1)
            
            print(f"Procesare {args.input}...")
            
            with open(args.input, "rb") as f:
                pdf_bytes = f.read()
            
            with open(args.delta, "r", encoding="utf-8") as f:
                delta_doc = json.load(f)
            
            # Aplică delta-uri
            images = apply_deltas(pdf_bytes, delta_doc)
            
            # Salvează DCP container
            dcp_out = args.output if args.output.endswith(".dcp.pdf") else "document.dcp.pdf"
            save_dcp_container(images, pdf_bytes, delta_doc, dcp_out)
            
            # Salvează și preview PNG (prima pagină)
            preview = args.output if not args.output.endswith(".dcp.pdf") else "output.png"
            if isinstance(images, list) and images:
                images[0].save(preview, "PNG")
            
            print(f"✓ DCP Container: {dcp_out}")
            print(f"✓ Preview: {preview}")
            
    except Exception as e:
        print(f"Eroare: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()