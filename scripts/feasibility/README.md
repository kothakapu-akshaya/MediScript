# Phase 01 feasibility scripts

These scripts reproduce the recognition experiments described in
[`docs/technical-feasibility.md`](../../docs/technical-feasibility.md). They use
fictional synthetic text and public datasets only. Do not add patient images.

## Setup

Run from the repository root. The virtual environment and generated fixtures are
ignored by Git.

```bash
python3 -m venv .local/venv
.local/venv/bin/pip install --upgrade pip
.local/venv/bin/pip install -r scripts/feasibility/requirements-feasibility.txt

cd scripts/feasibility
npm install
cd ../..
```

Download the two open-licensed fonts used for the synthetic fixtures:

```bash
mkdir -p .local/feasibility/fonts
curl -sL 'https://github.com/google/fonts/raw/main/ofl/kalam/Kalam-Regular.ttf' \
  -o .local/feasibility/fonts/Kalam-Regular.ttf
curl -sL 'https://github.com/google/fonts/raw/main/ofl/caveat/Caveat%5Bwght%5D.ttf' \
  -o .local/feasibility/fonts/Caveat.ttf
```

## Generate fixtures

```bash
.local/venv/bin/python scripts/feasibility/generate_fixtures.py \
  --font .local/feasibility/fonts/Kalam-Regular.ttf \
  --out .local/feasibility/fixtures/kalam

.local/venv/bin/python scripts/feasibility/generate_fixtures.py \
  --font .local/feasibility/fonts/Caveat.ttf \
  --out .local/feasibility/fixtures/caveat
```

## Text recognition

```bash
mkdir -p .local/feasibility/results

# Tesseract 5 via tesseract.js (WASM; no system binary needed)
NODE_PATH="$PWD/scripts/feasibility/node_modules" \
  node scripts/feasibility/tesseract_worker.js \
  .local/feasibility/fixtures/kalam \
  .local/feasibility/results/tesseract.json

# EasyOCR
.local/venv/bin/python scripts/feasibility/evaluate_text.py \
  --backend easyocr \
  --fixtures .local/feasibility/fixtures/kalam \
  --out .local/feasibility/results/easyocr.json

# TrOCR small handwritten
.local/venv/bin/python scripts/feasibility/evaluate_text.py \
  --backend trocr-small \
  --fixtures .local/feasibility/fixtures/kalam \
  --out .local/feasibility/results/trocr-small.json
```

`evaluate_text.py` also accepts `--backend trocr-base`. Model downloads are
cached outside the repository.

## Custom models

```bash
cd .local/feasibility
../../.local/venv/bin/python ../../scripts/feasibility/evaluate_digits.py
../../.local/venv/bin/python ../../scripts/feasibility/evaluate_marks.py
```

## Public-domain historical probe

Download the public-domain Gettysburg Address image from Wikimedia Commons,
crop a single line, and place it in a fixture directory with a
`ground_truth.json` entry. Keep the image local; do not commit it. See
`docs/technical-feasibility.md` for the measured example.

## Notes

- `tesseract_worker.js` uses `tesseract.js`, not native Tesseract. Native
  Tesseract requires the `tesseract-ocr` system package.
- The synthetic fixtures are not handwriting evidence. Report them only as
  execution, latency and cost checks.
- Peak RSS is reported by Python `resource` or Node `process.resourceUsage()`.
