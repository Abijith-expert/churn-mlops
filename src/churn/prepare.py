"""Clean the raw data and split it into train and test files.

    uv run python -m churn.prepare

Only two things happen here: duplicates are removed and the data is split.
Imputation and encoding stay inside the model pipeline (features.py), so they are
learned on the training rows only and applied the same way at serving time.
"""
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from churn.config import load_params
from churn.features import ID_COL, TARGET


def main() -> None:
    params = load_params()
    paths = params["data"]

    raw = pd.read_csv(paths["raw"])
    # A customer exported twice could land in both train and test (leakage).
    df = raw.drop_duplicates(subset=ID_COL)

    train, test = train_test_split(
        df,
        test_size=params["train"]["test_size"],
        random_state=params["seed"],
        stratify=df[TARGET],  # keep the same churn rate in both files
    )

    for key, part in (("train", train), ("test", test)):
        out = Path(paths[key])
        out.parent.mkdir(parents=True, exist_ok=True)
        part.to_csv(out, index=False)

    print(f"prepare: {len(raw)} raw rows, train {len(train)}, test {len(test)}")


if __name__ == "__main__":
    main()
