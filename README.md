# MediScript

MediScript is a local-first academic prototype that digitizes handwritten
medical prescriptions. It extracts prescription fields from a captured image
and presents them as structured, editable records for human validation, reducing
repetitive manual transcription at medical camps.

> **Status:** Phase 01 (technical feasibility) complete. The application is not
> yet implemented. See [Technical feasibility](docs/technical-feasibility.md)
> for measured OCR/HTR comparisons and the selected recognition stack.

## Problem

Doctors at medical camps write prescriptions by hand, and volunteers must
repeatedly read and re-enter this information into digital systems. MediScript
assists that transcription by combining document preprocessing, template-based
segmentation, handwriting recognition and a human-in-the-loop validation
workspace.

## Scope

MediScript digitizes information that is already present in a prescription
image. It does not create prescriptions, recommend medicines or provide
clinical advice.

Planned MVP scope:

- JPEG and PNG upload, with camera capture where the browser supports it.
- Image preview, rotation and zoom, plus basic quality assessment.
- Preprocessing, document alignment and template-based row/column segmentation.
- Handwriting and numerical recognition with timing-mark detection.
- Structured prescription rows with field-level uncertainty indicators.
- Side-by-side original image and editable extraction workspace.
- Human validation before a record is finalized.
- Local SQLite storage, prescription history and JSON/CSV export.
- Automated tests and public documentation.

Out of scope for the MVP: authentication, medicine catalogue matching, batch
processing, multilingual handwriting, clinical decision support and integration
with external healthcare systems.

## Planned workflow

```text
Image capture/upload
  -> Validation and original image storage
  -> Quality assessment and preprocessing
  -> Template alignment and segmentation
  -> Field-specific recognition
  -> Structured extraction with uncertainty flags
  -> Human review and correction
  -> Validated record storage and export
```

## Proposed architecture

Technology choices remain provisional until technical feasibility is verified.

- **Backend:** Python with FastAPI, bound to localhost by default.
- **Frontend:** React, TypeScript and Vite.
- **Database:** SQLite.
- **Image processing:** OpenCV, Pillow and NumPy.
- **Recognition:** selected after comparison experiments; separate interfaces for
  handwritten text, numbers and timing marks so models can be substituted.
- **Testing:** pytest (backend), Vitest and Testing Library (frontend), and
  Playwright where feasible.

Recognition is field-specific and template-driven. The project starts with a
clearly labelled fictional development template; compatibility with a real camp
template is not claimed until it has been tested.

### Selected recognition stack

Phase 01 measured CPU-only OCR/HTR options on synthetic lines and one
public-domain historical sample:

- **EasyOCR 1.7.2** is the default line recognizer (pure Python, CPU, Apache-2.0
  code). It was the most robust option on the real cursive probe, at roughly
  2 s per line and 0.9 GB peak memory.
- **Tesseract 5** is the optional fast fallback for printed and digit-only
  fields when the native package is installed (about 0.09 s per line, 137 MB).
- **TrOCR** remains experimental and disabled by default; it was slower, less
  accurate and prone to hallucinated text in the tested domains.

Synthetic-font metrics are feasibility evidence only, not clinical accuracy.
Low-confidence or conflicting outputs must be marked unknown and validated by a
human. See [Technical feasibility](docs/technical-feasibility.md) for the full
methodology, results and dataset-licensing assessment.

## Repository layout

```text
MediScript/
  backend/
    src/mediscript/     # api, core, imaging, recognition, extraction, storage, schemas
    tests/
  frontend/
    src/
    tests/
  configs/
    templates/          # versioned template region definitions
  scripts/              # reproducible local utilities
  docs/                 # public documentation
  tests/
    fixtures/           # fictional, de-identified test data only
  README.md
  LICENSE
  .gitignore
  .gitattributes
  .editorconfig
```

Directories are created as each phase needs them; the repository avoids empty
scaffolding. Private instructions, datasets, model caches, checkpoints and local
application data are excluded from version control.

## Getting started

The implementation is not available yet. Once the backend and frontend phases
are complete, this section will document supported runtime versions, dependency
installation, running the local server and executing the test suites.

## Medical safety and privacy

MediScript is an academic prototype, not a clinical product.

- Never generate prescriptions or recommend treatments.
- Never invent missing medicine information.
- Preserve the original image and the original recognition result.
- Flag unreadable or uncertain fields instead of guessing.
- Require a human to confirm the transcription before saving a validated record.
- Refer ambiguous medical instructions to the prescribing doctor.
- Use only fictional or appropriately de-identified data in this repository.
- Do not transmit patient data to external services by default.

## Contributing

Development happens on phase-specific feature branches. Each phase is validated,
reported and reviewed before integration. Commit messages describe a single
meaningful change, and no AI attribution trailers are added.

## License

Released under the MIT License. See [LICENSE](LICENSE).
