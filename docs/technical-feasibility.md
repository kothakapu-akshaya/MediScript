# Phase 01 — Technical Feasibility

Date: 2026-12-12  
Status: Research complete; recognition stack selected for the MVP  
Scope: CPU-only feasibility work. No application implementation was started.

> These results are feasibility measurements on synthetic fixtures and one
> public-domain historical sample. They are **not** clinical accuracy claims and
> do not establish performance on real medical-camp prescriptions.

## 1. Objectives

- Assess the local CPU environment for OCR/HTR work.
- Compare open-source, CPU-compatible OCR and handwriting recognizers.
- Run reproducible recognition experiments with measured accuracy, latency and
  memory.
- Assess dataset licensing and suitability.
- Investigate custom digit/timing-mark training and fine-tuning feasibility.
- Select a primary recognition pipeline and a fallback for the MVP.

## 2. Environment

| Item | Observed value |
| --- | --- |
| OS | Debian GNU/Linux 13 (trixie) |
| CPU | AMD Ryzen 5 3500U, 4 cores / 8 threads, 2.1 GHz max |
| RAM | 15 GiB total (about 9 GiB available during tests) |
| GPU | None; CPU-only |
| Python | 3.13.5 in an isolated `.local/venv` |
| PyTorch | 2.15.0+cpu |
| Transformers | 5.27.1 |
| EasyOCR | 1.7.2 |
| scikit-learn | 1.10.0 |
| Node.js | 26.15.0 |
| Tesseract experiment | tesseract.js 6.0.1 (Tesseract 5 engine via WebAssembly) |

The system Python was not modified. All Python dependencies were installed in an
ignored local virtual environment.

## 3. Method

### 3.1 Text fixtures

Eight fictional prescription-like lines (for example `Paracetamol 500 mg`) were
rendered with two open-licensed handwriting fonts, **Kalam** and **Caveat**, with
mild rotation, blur and noise. This produced 16 synthetic line images. The
generator and ground truth are reproducible with
`scripts/feasibility/generate_fixtures.py`.

Synthetic text is useful for checking that a pipeline runs and for rough speed
and cost comparison. It is **not** evidence of handwriting accuracy, because the
glyphs come from fonts rather than real writers.

### 3.2 Historical handwriting probe

One line from the public-domain Gettysburg Address manuscript (Wikimedia
Commons, `Blisscopy-1.jpg`) was cropped and transcribed as
`Four score and seven years ago our fathers`. This is a single out-of-domain
stress test of 19th-century cursive, not a benchmark and not representative of
modern medical handwriting. The image is kept local and is not committed.

### 3.3 Metrics

- **CER:** character edit distance divided by reference characters.
- **WER:** word edit distance divided by reference words.
- Lower is better. Text is lower-cased and whitespace-normalized.
- Latency is per-image inference time after model/worker initialization.
- Peak RSS is the process peak resident memory reported by the runtime.

### 3.4 Custom model probes

- An `MLPClassifier` was trained on scikit-learn's bundled UCI handwritten-digit
  dataset (8x8 images), with a stratified 80/20 split.
- A HOG + RBF-SVM classifier was trained on 600 synthetic 64x64 images with four
  classes: blank, filled circle, check and cross, using a stratified 80/20 split.
- One TrOCR forward/backward optimization step was measured to estimate CPU
  fine-tuning cost.

## 4. Results

### 4.1 Synthetic line recognition

Kalam fixtures (8 images):

| Backend | CER | WER | Mean latency | Peak RSS |
| --- | ---: | ---: | ---: | ---: |
| Tesseract 5 WASM | 0.0304 | 0.1667 | 0.089 s | 137 MB |
| EasyOCR | 0.0820 | 0.2083 | 1.910 s | 887 MB |
| TrOCR small handwritten | 0.2053 | 0.6667 | 0.833 s | 716 MB |
| TrOCR base handwritten | 0.3327 | 0.9167 | 6.354 s | 1,826 MB |

Caveat fixtures (8 images):

| Backend | CER | WER | Mean latency | Peak RSS |
| --- | ---: | ---: | ---: | ---: |
| Tesseract 5 WASM | 0.0156 | 0.0417 | 0.088 s | 130 MB |
| EasyOCR | 0.0000 | 0.0000 | 2.723 s | 883 MB |
| TrOCR small handwritten | 0.2872 | 0.6250 | 1.525 s | 716 MB |

Combined synthetic set (16 images):

| Backend | CER | WER | Mean latency |
| --- | ---: | ---: | ---: |
| Tesseract 5 WASM | 0.0230 | 0.1042 | 0.088 s |
| EasyOCR | 0.0410 | 0.1042 | 2.317 s |
| TrOCR small handwritten | 0.2463 | 0.6459 | 1.179 s |

Observations:

- Tesseract was the cheapest and most accurate on these clean, font-generated
  lines.
- EasyOCR was close on one font and exact on the other, but is roughly 26x
  slower per line in this setup.
- TrOCR small was consistently weaker on the rendered-font domain and often
  appended spurious punctuation. TrOCR base was slower and worse; it is not a
  viable default on this CPU.
- Results do not transfer to real handwriting. The synthetic fixtures are an
  execution and cost check only.

### 4.2 Historical handwriting probe

| Backend | Hypothesis | CER | WER | Latency |
| --- | --- | ---: | ---: | ---: |
| Tesseract 5 WASM | *(empty)* | 1.0000 | 1.0000 | 0.103 s |
| EasyOCR | `four pcoo ahOU Levexv 086 ouv fareus tees` | 0.5952 | 0.8750 | 2.505 s |
| TrOCR small handwritten | `science work because you want you anything enough than` | 1.0476 | 1.3750 | 1.164 s |

The TrOCR output is a hallucination rather than a transcription; CER above 1.0
reflects extra inserted characters. This demonstrates a real safety risk:
recognizers can produce fluent but unsupported text. The pipeline must preserve
raw output, expose confidence/unknown states, and require human confirmation.

### 4.3 Custom digit model

| Item | Result |
| --- | ---: |
| Dataset | UCI handwritten digits via `sklearn.datasets.load_digits` (8x8) |
| Train / test | 1,437 / 360 |
| Model | StandardScaler + MLP (64 hidden units) |
| Accuracy | 0.9833 |
| Macro F1 | 0.9832 |
| Training time | 1.41 s |
| Prediction time | 0.007 ms/sample |
| Peak RSS | 133 MB |

This shows a lightweight custom digit model trains in seconds on the target CPU.
It does **not** show accuracy on prescription digits, which differ in resolution,
stroke style and segmentation.

### 4.4 Synthetic timing-mark model

| Item | Result |
| --- | ---: |
| Dataset | 600 synthetic marks (blank, circle, check, cross) |
| Train / test | 480 / 120 |
| Model | HOG + StandardScaler + RBF-SVM |
| Accuracy | 1.0000 |
| Macro F1 | 1.0000 |
| Training time | 0.17 s |
| Prediction time | 0.50 ms/sample |
| Peak RSS | 151 MB |

The perfect score is a warning, not a triumph: the synthetic classes are easily
separable. It proves the training/evaluation path works; real template marks and
real writers are required before any accuracy claim.

### 4.5 Fine-tuning probe

| Item | Result |
| --- | ---: |
| Model | TrOCR small handwritten, 61.6M parameters |
| One forward + backward step | 1.91 s |
| Peak RSS during step | 1,015 MB |
| Checkpoint size on disk | 471 MB |
| TrOCR base checkpoint | 1.3 GB |

A single CPU optimization step is feasible, so full or adapter fine-tuning is
not blocked by tooling. However, no appropriately licensed, modern English
handwriting training set is currently available locally. A 1,000-step run would
cost roughly 32 minutes of raw compute before data loading, validation and
experimentation, and training on synthetic fonts would not produce a trustworthy
model. Fine-tuning is therefore deferred and must be justified by real,
de-identified samples.

## 5. Dataset and licensing assessment

| Source | Content | Terms observed | Decision |
| --- | --- | --- | --- |
| IAM Handwriting Database | English handwritten forms and lines | Free for non-commercial research; registration and citation; not redistributable | Suitable for later research only; do not commit images; registration/terms must be completed by the user |
| CVL Database | English/German handwriting | Free for non-commercial research; citation required | Candidate for later evaluation; no redistribution |
| READ ICFHR 2016 / Bozen | Early Modern German historical manuscripts | CC BY 4.0 | Not suitable for English prescription recognition |
| UCI handwritten digits | 8x8 digit images | CC BY 4.0 | Used for the custom digit probe with attribution |
| Synthetic fixtures + Kalam/Caveat fonts | Fictional prescription-like lines | Fonts are SIL OFL; fixtures generated locally | Used for execution/cost tests; not evidence of real-world accuracy |
| Public-domain historical line | Gettysburg Address manuscript | Public domain (Wikimedia Commons) | Out-of-domain stress test only |
| Kaggle prescription datasets | Mixed handwriting/prescription images | Licences vary; provenance and consent often unclear | Rejected unless a specific dataset's licence and de-identification are verified |
| Real medical-camp images | Target domain | Consent, de-identification and local-only handling required | Not used in this phase |

No dataset, model cache, checkpoint or patient image is committed. Downloaded
models remain in local caches.

## 6. Selected recognition pipeline

### Primary: EasyOCR 1.7.2

- Pure-Python installation, CPU execution and no system OCR binary requirement.
- Apache-2.0 code; downloaded model weights must be reviewed before any
  redistribution.
- Best partial result on the real cursive probe and robust on both synthetic
  fonts.
- Accept the measured cost: roughly 1.9–2.7 s per line crop and about 0.9 GB
  peak RSS. Batch/page-level processing in Phase 02 must measure the real cost.

### Fast fallback: Tesseract 5

- Apache-2.0, very low latency and memory; best synthetic CER.
- Requires the native `tesseract-ocr` package in the backend environment. It was
  **not** installed here because sudo is unavailable; the experiment used the
  WASM build. Native performance is expected to be comparable or better but was
  not measured.
- Use for printed text, digit-only crops (whitelist) and low-latency fallback
  when available.

### Experimental only: TrOCR small

- Keep behind a recognition interface; do not enable by default.
- Rejected as the default because of weaker accuracy, 0.5–1.8 GB model/cache
  cost, CPU latency, hallucination risk and unclear weight licensing inherited
  from IAM-derived training data.
- Revisit only with licensed modern handwriting data and a measured fine-tuning
  experiment.

### Custom ML contribution

- Phase 03 will build field-specific digit verification and timing-mark
  classification on top of template segmentation.
- The digit MLP and mark HOG/SVM results justify a small-model path, but both
  must be retrained and evaluated on real, de-identified crops.
- Confidence thresholds should map to `unknown`, never to guessed values.

### Fallback strategy

1. Try EasyOCR on the field crop.
2. If unavailable or below the confidence threshold, try Tesseract (if
   installed); for numeric fields use a digit whitelist.
3. Cross-check isolated digits with the custom digit model where practical.
4. Mark low-confidence or conflicting outputs as `unknown`/needs review.
5. Human transcription validation remains mandatory; the fallback is manual
   correction, never invented medicine information.

## 7. Limitations

- Synthetic fonts are not handwriting. All synthetic CER/WER values are
  feasibility indicators only.
- The historical probe is one out-of-domain sample of 19th-century cursive; it
  is not a medical-handwriting benchmark.
- No real prescription images or modern annotated handwriting were available
  under a verified licence during this phase.
- Native Tesseract was not measured; only the WASM build was available.
- EasyOCR and Tesseract model-weight licences need a final review before
  redistribution or deployment beyond the academic prototype.
- Page-level detection, segmentation errors and preprocessing effects were not
  measured; those belong to Phase 02.
- Fine-tuning was probed for cost only, not executed to convergence.

## 8. Reproduction

See `scripts/feasibility/README.md`. Pinned experiment dependencies are in
`scripts/feasibility/requirements-feasibility.txt` and
`scripts/feasibility/package.json`.

## 9. Recommendation

Proceed to Phase 02 with **EasyOCR as the working recognizer**, **Tesseract as an
optional fast fallback**, and **TrOCR disabled by default**. Build the
recognition interface now so engines can be swapped. Do not claim handwriting
accuracy until Phase 08 evaluates held-out, appropriately licensed samples.
