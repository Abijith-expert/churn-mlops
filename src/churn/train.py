"""Train the churn model, evaluate it on the test set and save it (Day 1 version).

    uv run python -m churn.train
"""
from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, roc_auc_score

from churn.config import load_params
from churn.features import build_pipeline, split_xy


def main() -> None:
    params = load_params()
    processed = Path(params["data"]["processed_dir"])

    X_train, y_train = split_xy(pd.read_csv(processed / "train.csv"))
    X_test, y_test = split_xy(pd.read_csv(processed / "test.csv"))

    # The whole preprocessing is inside the pipeline: it learns from train only.
    pipeline = build_pipeline(params["train"], params["seed"])
    pipeline.fit(X_train, y_train)

    proba = pipeline.predict_proba(X_test)[:, 1]  # column 1 = probability of churn
    roc_auc = roc_auc_score(y_test, proba)  # ranking quality, threshold-free
    accuracy = accuracy_score(y_test, proba >= 0.5)
    baseline = 1 - y_test.mean()  # accuracy of "nobody churns": the bar to beat

    Path("models").mkdir(exist_ok=True)
    joblib.dump(pipeline, "models/model.joblib")  # one file: preprocessing + model

    print(f"train: roc_auc={roc_auc:.4f} accuracy={accuracy:.4f} (baseline {baseline:.4f})")


if __name__ == "__main__":
    main()
