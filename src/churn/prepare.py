"""Stage 1 of the pipeline: validate the raw data, clean it and split it.

    uv run python -m churn.prepare

Only duplicates are removed here, then the data contract (schema.py) is checked.
Imputation and encoding stay inside the model pipeline (features.py), so they are
learned on the training rows only.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from churn.config import load_params
from churn.features import ID_COLUMN, TARGET
from churn.schema import RAW_SCHEMA


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Drop duplicate customers (the same id exported twice by the CRM)."""
    # A customer present twice could land in both train and test: optimistic metrics.
    return df.drop_duplicates(subset=ID_COLUMN).reset_index(drop=True)


def split(df: pd.DataFrame, test_size: float, seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Stratified split: train and test keep the same churn rate."""
    return train_test_split(df, test_size=test_size, random_state=seed, stratify=df[TARGET])


def main() -> None:
    params = load_params()
    raw = pd.read_csv(params["data"]["raw_path"])
    # Training fails fast: any invalid row stops the pipeline (scoring quarantines
    # instead, see schema.quarantine). lazy=True reports every problem at once.
    df = RAW_SCHEMA.validate(clean(raw), lazy=True)
    train, test = split(df, params["data"]["test_size"], params["seed"])

    out = Path(params["data"]["processed_dir"])
    out.mkdir(parents=True, exist_ok=True)
    # lineterminator="\n": identical bytes on every OS, so DVC hashes match (Lab 2.1).
    train.to_csv(out / "train.csv", index=False, lineterminator="\n")
    test.to_csv(out / "test.csv", index=False, lineterminator="\n")

    print(f"prepare: {len(raw)} raw rows, train {len(train)}, test {len(test)}")


if __name__ == "__main__":
    main()
