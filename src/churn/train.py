"""Train the churn pipeline, evaluate it on the test set and save it.

    uv run python -m churn.train
"""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, roc_auc_score

from churn.config import load_params
from churn.features import build_pipeline, split_xy


def main() -> None:
    params = load_params()
    paths = params["data"]

    X_train, y_train = split_xy(pd.read_csv(paths["train"]))
    X_test, y_test = split_xy(pd.read_csv(paths["test"]))

    pipeline = build_pipeline(params)
    pipeline.fit(X_train, y_train)

    proba = pipeline.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, proba)
    acc = accuracy_score(y_test, (proba >= 0.5).astype(int))
    # Accuracy of always predicting "nobody churns": the bar the model must beat.
    baseline = accuracy_score(y_test, [0] * len(y_test))

    model_path = Path(paths["model"])
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, model_path)

    print(
        f"train: ROC AUC {auc:.4f}, accuracy {acc:.4f}, "
        f"baseline {baseline:.4f} -> {model_path}"
    )


if __name__ == "__main__":
    main()
