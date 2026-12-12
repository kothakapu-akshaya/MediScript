#!/usr/bin/env python3
"""Train and evaluate a lightweight custom digit classifier as an ML feasibility test.

Uses scikit-learn's bundled UCI handwritten digits dataset (8x8 images). This is
a separate optical character recognition domain from prescription line images;
results only show that a small CPU model can be trained and measured quickly.
"""

from __future__ import annotations

import json
import resource
import time
from pathlib import Path

import numpy as np
from sklearn.datasets import load_digits
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def main() -> None:
    data = load_digits()
    x_train, x_test, y_train, y_test = train_test_split(
        data.data, data.target, test_size=0.2, random_state=2026, stratify=data.target
    )

    model = make_pipeline(
        StandardScaler(),
        MLPClassifier(hidden_layer_sizes=(64,), max_iter=400, random_state=2026),
    )

    start = time.perf_counter()
    model.fit(x_train, y_train)
    train_seconds = time.perf_counter() - start

    start = time.perf_counter()
    predictions = model.predict(x_test)
    predict_seconds = time.perf_counter() - start

    result = {
        "dataset": "sklearn.datasets.load_digits (UCI handwritten digits, 8x8)",
        "train_samples": int(len(x_train)),
        "test_samples": int(len(x_test)),
        "train_seconds": round(train_seconds, 4),
        "predict_seconds_total": round(predict_seconds, 4),
        "predict_milliseconds_per_sample": round(predict_seconds * 1000 / len(x_test), 3),
        "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "macro_f1": round(float(f1_score(y_test, predictions, average="macro")), 4),
        "model": "StandardScaler + MLPClassifier(hidden_layer_sizes=(64,), max_iter=400)",
        "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
    }
    out = Path("results/digits.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
