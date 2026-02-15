# Delta Container Protocol (DCP)
## Specification v1.0

---

## 1. Scope

Delta Container Protocol (DCP) defines a deterministic, non-destructive method for modifying immutable documents (e.g., PDF) by applying structured visual deltas over an immutable source.

DCP standardizes:

- Delta representation
- Coordinate space
- Container layout
- Rendering semantics
- Round-trip regeneration

DCP does NOT define UI, OCR, or semantic reconstruction.

---

## 2. Architectural Model

```
Result = Render(Original, Delta)
```

Where:

- **Original** = immutable source document
- **Delta** = structured intent description
- **Result** = derived visual artifact

Original is never modified.

---

## 3. Document Coordinate Space (DCS)

- **Range**: [0,1] × [0,1]
- **Origin**: bottom-left
- **X axis**: 0 = left edge, 1 = right edge
- **Y axis**: 0 = bottom edge, 1 = top edge

**Rationale**: Matches PDF native user-space coordinates.

All delta bounding boxes use DCS.

---

## 4. Delta Schema Versioning

Delta documents contain:

```json
"spec": "MAJOR.MINOR"
```

**Rules**:

- Major increment → breaking changes
- Minor increment → additive backward-compatible changes

**Engine behavior**:

- Reject if major > supported major version
- Accept if same major and minor ≤ supported minor version

---

## 5. Delta Document Structure

```json
{
  "spec": "1.0",
  "source": {
    "phash": "string",
    "pages": 1,
    "dcs": "normalized"
  },
  "deltas": [],
  "meta": {
    "is_dcp_source": false
  }
}
```

---

## 6. Operations

### erase

Whiteout region.

**Effect**: `fill(bbox, background_color)`

### replace

Atomic composition: `erase + draw_text`

**Guarantee**: No original pixels remain visible under new content.

---

## 7. Delta Entry

```json
{
  "id": "uuid",
  "ts": 1700000000000,
  "page": 0,
  "op": "erase | replace",
  "bbox": [x, y, w, h],
  
  "content": {
    "type": "text",
    "value": "POST CAUTAT"
  },
  
  "style": {
    "font": "Arial",
    "size": 0.03,
    "color": "#000000",
    "baseline": 0.65
  },
  
  "pre_phash": "optional",
  "prev": "optional",
  "sig": "optional"
}
```

---

## 8. Field Semantics

### page

- Type: integer ≥ 0
- 0 = first page
- If page ≥ source.pages → Engine MUST reject
- No auto-page-creation allowed

### baseline

- Type: float ∈ [0,1]
- 0 = top of bbox
- 1 = bottom of bbox
- 0.65 = default (approximate Latin baseline)

### color

- Format: sRGB hex `#RRGGBB`

### pre_phash

- If present → Engine SHOULD validate before applying delta
- On mismatch → Transaction MUST abort
- Algorithm: pHash (perceptual) or SHA256 (exact bytes)

---

## 9. Transaction Semantics

A delta document represents a single atomic transaction.

If any delta fails validation → entire render MUST fail.

Partial application is forbidden.

---

## 10. Font Resolution Strategy

Engines resolve fonts in this order:

1. **Embedded** font in container (if present)
2. **System** font (by family name)
3. **Engine default** fallback

**Warning**: Pixel-identical output across different systems requires font embedding.

---

## 11. Container Format

**Recommended filename**: `example.dcp.pdf`

**MIME type**: `application/dcp+pdf`

**Container contents**:

- Main page: Rendered result (flattened visual)
- Embedded file: `original.pdf` (immutable source)
- Embedded file: `delta.json` (intent description)

Opening the container displays the rendered result.

---

## 12. Determinism Requirement

Given identical inputs:

- `original.pdf`
- `delta.json`
- Render parameters (DPI, color space)

Output MUST be pixel-identical.

**Round-trip test**:

```
DCP → extract → regenerate → compare
```

---

## 13. Security Considerations

### Delta Injection
- Escape `content.value` when exporting to HTML contexts
- Sanitize `style.font` paths (prevent path traversal)

### Hash Collision
- `pre_phash` using perceptual hashing is acceptable for MVP
- For legal documents: prefer `pre_sha256` on exact region bytes

### Container Integrity
- Embedded files may be replaced by third parties
- Future versions SHOULD support digital signatures for tamper-evidence

---

## 14. What DCP Is Not

- Not a PDF editor
- Not a structural PDF modifier  
- Not an OCR system
- Not a semantic parser

DCP is a **compositional rendering protocol**.

---

## 15. Relationship to Existing Standards

- **PDF/A-3** → Transport layer (container format)
- **XFA** → Interactive forms (DCP is non-interactive and immutable)
- **FDF** → Form field data only (DCP modifies visual surface, not just fields)

---

## 16. License and Governance

**Specification**: Creative Commons BY 4.0

**Reference Implementation**: MIT License

**Governance**: Open protocol. Any implementation conforming to this specification may claim:

> "DCP v1.0 compliant"
```