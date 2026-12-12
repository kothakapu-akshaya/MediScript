#!/usr/bin/env python3
"""Measure CER, WER and latency for a recognition backend on line images.

Backends:
  trocr-small / trocr-base : pretrained TrOCR handwritten checkpoints
  easyocr                  : EasyOCR English reader

Metrics are computed on the supplied ground-truth file. Results are only valid
for that fixture set and must not be presented as clinical accuracy.
"""

from __future__ import annotations

import argparse
import json
import resource
import time
from pathlib import Path


def edit_distance(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            current.append(
                min(
                    previous[j] + 1,
                    current[j - 1] + 1,
                    previous[j - 1] + (ca != cb),
                )
            )
        previous = current
    return previous[-1]


def normalize(text: str) -> str:
    return " ".join(text.lower().split())


def cer(reference: str, hypothesis: str) -> float:
    reference, hypothesis = normalize(reference), normalize(hypothesis)
    if not reference:
        return 0.0 if not hypothesis else 1.0
    return edit_distance(reference, hypothesis) / len(reference)


def wer(reference: str, hypothesis: str) -> float:
    ref, hyp = normalize(reference).split(), normalize(hypothesis).split()
    if not ref:
        return 0.0 if not hyp else 1.0
    return edit_distance(ref, hyp) / len(ref)


def load_trrocr(name: str):
    import torch
    from PIL import Image
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel

    checkpoint = f"microsoft/{name}-handwritten"
    processor = TrOCRProcessor.from_pretrained(checkpoint)
    model = VisionEncoderDecoderModel.from_pretrained(checkpoint)
    model.eval()

    def recognize(path: Path) -> str:
        image = Image.open(path).convert("RGB")
        pixel_values = processor(images=image, return_tensors="pt").pixel_values
        with torch.inference_mode():
            ids = model.generate(pixel_values, max_new_tokens=32)
        return processor.batch_decode(ids, skip_special_tokens=True)[0]

    return recognize


def load_easyocr():
    import easyocr

    reader = easyocr.Reader(["en"], gpu=False)

    def recognize(path: Path) -> str:
        parts = reader.readtext(str(path), detail=0, paragraph=True)
        return " ".join(parts)

    return recognize


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", required=True, choices=["trocr-small", "trocr-base", "easyocr"])
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    records = json.loads((args.fixtures / "ground_truth.json").read_text())
    recognize = load_trrocr(args.backend) if args.backend.startswith("trocr") else load_easyocr()

    rows = []
    for record in records:
        start = time.perf_counter()
        hypothesis = recognize(args.fixtures / record["image"])
        elapsed = time.perf_counter() - start
        rows.append(
            {
                "image": record["image"],
                "reference": record["text"],
                "hypothesis": hypothesis,
                "cer": round(cer(record["text"], hypothesis), 4),
                "wer": round(wer(record["text"], hypothesis), 4),
                "seconds": round(elapsed, 4),
            }
        )
        print(f"{record['image']}: {hypothesis!r} ({elapsed:.2f}s)")

    count = len(rows)
    summary = {
        "backend": args.backend,
        "samples": count,
        "mean_cer": round(sum(r["cer"] for r in rows) / count, 4),
        "mean_wer": round(sum(r["wer"] for r in rows) / count, 4),
        "mean_seconds": round(sum(r["seconds"] for r in rows) / count, 4),
        "total_seconds": round(sum(r["seconds"] for r in rows), 4),
        "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
        "rows": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"}, indent=2))


if __name__ == "__main__":
    main()
