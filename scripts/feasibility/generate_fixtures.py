#!/usr/bin/env python3
"""Generate fictional, synthetic prescription lines for OCR/HTR feasibility tests.

The generated images are not clinical data. They use open-licensed handwriting
fonts and randomized transforms to provide a reproducible smoke test only.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

TEXTS = [
    "Paracetamol 500 mg",
    "Amoxicillin 250 mg",
    "Cetirizine 10 mg",
    "Metformin 500 mg",
    "Omeprazole 20 mg",
    "Ibuprofen 400 mg",
    "Diclofenac 50 mg",
    "Ranitidine 150 mg",
]


def render(text: str, font_path: Path, rng: random.Random) -> Image.Image:
    width, height = 1280, 160
    image = Image.new("RGB", (width, height), "white")
    font = ImageFont.truetype(str(font_path), 76)
    draw = ImageDraw.Draw(image)
    draw.text((60, 35), text, fill=(20, 20, 20), font=font)

    # Mild rotation, blur and noise approximate capture variation.
    image = image.rotate(rng.uniform(-1.5, 1.5), expand=True, fillcolor="white")
    image = image.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.2, 0.7)))

    pixels = image.load()
    for _ in range(width * height // 400):
        x = rng.randrange(image.width)
        y = rng.randrange(image.height)
        value = rng.randrange(170, 245)
        pixels[x, y] = (value, value, value)
    return image


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--font", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("fixtures"))
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)
    records = []
    for index, text in enumerate(TEXTS, start=1):
        name = f"line_{index:02d}.png"
        render(text, args.font, rng).save(args.out / name)
        records.append({"image": name, "text": text})

    (args.out / "ground_truth.json").write_text(
        json.dumps(records, indent=2) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(records)} synthetic lines to {args.out}")


if __name__ == "__main__":
    main()
