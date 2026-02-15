# Delta Container Protocol (DCP)

**Immutable PDF Editing via Deterministic Overlay**

Delta Container Protocol (DCP) is an open protocol that enables reliable modification of PDF documents **without editing their internal structure**.

Instead of altering PDF objects, fonts, or cross-reference tables, DCP treats a PDF as an immutable visual substrate and applies a deterministic overlay described by a delta ledger.

This produces stable, reversible, and auditable document transformations.

---

## Core Idea

Traditional PDF editors attempt *surgery* on complex internal PDF structures.

DCP applies a *prosthesis*:

```
Original PDF (immutable)
        +
Delta Recipe (JSON)
        →
Rendered Result (flattened image)
```

The original file is never modified.

## Demo

### Before (blank form)
![Before](screenshots/before.png)

### After (filled using DCP)
![After](screenshots/after.png)

---

## What DCP Does

### ✔ Works on Almost Any PDF

If a PDF can be rendered as an image, DCP can process it:

* Scanned PDFs
* PDFs from Word / LibreOffice
* PDFs with embedded fonts
* Read-only PDFs (no password)

Reason:
DCP operates only on rendered pixels.

---

### ✔ Deterministic Visual Replacement

DCP can:

* Erase rectangular regions
* Insert text
* Control position
* Control size
* Control baseline
* Control color

Given the same inputs, the output is identical.

---

### ✔ Round-Trip Reproducibility

From a DCP container you can extract:

* `original.pdf`
* `delta.json`

and regenerate the exact same output again.

---

### ✔ Auditability

Every modification is stored as a human-readable JSON recipe.

You can inspect what changed, where, and in which order.

---

### ✔ Corruption-Safe

DCP never touches:

* PDF object trees
* Fonts
* Streams
* Cross-reference tables

Therefore it cannot corrupt PDFs.

---

## What DCP Does NOT Do (By Design)

These are architectural choices, not bugs.

### ❌ No Internal PDF Text Editing

Inserted text is drawn as pixels.

* Copy/Paste → No
* Search → No

---

### ❌ No Semantic Understanding

DCP does not know:

* paragraphs
* tables
* headings
* columns

It only knows rectangular regions.

---

### ❌ No Text Reflow

If text is longer than its bounding box, it will overflow.

---

### ❌ No PDF/A Compliance Validation

The output is a standard PDF with embedded files, but not validated as strict PDF/A.

---

### ❌ No Automatic Page Creation

Pages are never added automatically.

---

## Why This Approach Exists

PDF is not a true editable document format.
It is a finalized page description format.

DCP accepts this reality and stops pretending PDF is editable.

Instead:

> PDF becomes a substrate.
> Delta becomes the document.

---

## How DCP Differs from Other Formats

| Technology        | Edits PDF Internals | Deterministic | Reversible | Human-Readable Changes |
| ----------------- | ------------------- | ------------- | ---------- | ---------------------- |
| Acrobat / Editors | Yes                 | No            | No         | No                     |
| PDF Annotations   | Partial             | No            | No         | No                     |
| XFA / Forms       | Yes                 | No            | No         | No                     |
| Git (code)        | N/A                 | Yes           | Yes        | Yes                    |
| **DCP**           | **No**              | **Yes**       | **Yes**    | **Yes**                |

DCP is essentially **Git for 2D document surfaces**.

---

## DCP Container Format

A DCP file is a PDF containing:

* Flattened rendered pages (what you see)
* Embedded `original.pdf`
* Embedded `delta.json`

Recommended extension:

```
document.dcp.pdf
```

---

## Delta JSON Structure (Simplified)

```json
{
  "spec": "1.0",
  "deltas": [
    {
      "id": "1",
      "page": 0,
      "op": "replace",
      "bbox": [x, y, w, h],
      "content": { "type": "text", "value": "Hello" },
      "style": {
        "size": 0.03,
        "baseline": 0.65,
        "color": "#000000"
      }
    }
  ]
}
```

Coordinates are normalized:

* X: 0 = left, 1 = right
* Y: 0 = bottom, 1 = top

---

## Installation (Current MVP)

Requires Python 3.10+

```bash
pip install pymupdf pillow imagehash numpy scipy
```

Clone repository:

```bash
git clone https://github.com/SergiuLeonard/delta-pdf-mvp
cd delta-pdf-mvp
```

---

## Basic Usage

### Create DCP Container

```bash
python main.py -i input.pdf -d delta.json -o document.dcp.pdf
```

Outputs:

* document.dcp.pdf
* output.png (preview)

---

### Regenerate From DCP

```bash
python main.py --regenerate -i document.dcp.pdf -o regen.png
```

---

## Design Philosophy

* Immutability over mutation
* Composition over modification
* Determinism over heuristics
* Transparency over hidden logic

---

## When to Use DCP

* Forms
* Certificates
* Contracts
* Administrative documents
* Archival corrections

---

## When NOT to Use DCP

* Books
* Magazines
* Complex typography
* Flowing multi-column layouts

---

## Status

* Protocol: DCP v1.0 (stable)
* Engine: v0.x (reference implementation)

---

## License

Protocol specification: CC-BY 4.0
Reference implementation: MIT

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)


## Quick Test

```bash
git clone https://github.com/SergiuLeonard/delta-pdf-mvp.git
cd delta-pdf-mvp

python viewer.py
# select area, type TEST, close window

python main.py -i examples/blank_form.pdf -d delta.json

python main.py --regenerate -i document.dcp.pdf -o test.png

## Re-Test

1️⃣ Delete only generated files

rm delta.json
rm delta_generated.json
rm output.png
rm filled_form.dcp.pdf

DO NOT delete:

blank_form.pdf
main.py
viewer.py

2️⃣ Regenerate empty preview

python main.py -i blank_form.pdf -d examples/empty.json

3️⃣ Open the viewer

python viewer.py

Select new fields.
Write what you want.
      Joe Doe
      01.01.1990
      Software Engineer
      5000 USD
Close.

Creates: delta_generated.json

4️⃣ Activate delta

cp delta_generated.json delta.json

5️⃣ Generate DCP

python main.py -i blank_form.pdf -d delta.json -o filled_form.dcp.pdf