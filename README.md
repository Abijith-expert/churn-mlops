# churn

Customer churn model for a telecom operator, rebuilt from a notebook
(`notebooks/`) as a reproducible Python package. The same commands give the
same ROC AUC on any machine.

## Requirements

- [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 from `.python-version`)
- `make` (optional, see the Windows commands below)

## Run it

| Step    | With make      | Without make (Windows PowerShell)                                                                           |
|---------|----------------|-------------------------------------------------------------------------------------------------------------|
| install | `make install` | `uv sync`                                                                                                   |
| data    | `make data`    | `uv run python -m churn.data --n 5000 --seed 42 --out data/raw/customers.csv` then `uv run python -m churn.prepare` |
| train   | `make train`   | `uv run python -m churn.train`                                                                              |

Expected output:

```
prepare: 5025 raw rows, train 4000, test 1000
train: ROC AUC 0.8428, accuracy 0.7940, baseline 0.7270 -> models/model.joblib
```

`baseline` is the accuracy of predicting "nobody churns". The model must beat it.

## Layout

- `params.yaml`: the only place for the seed, paths and hyperparameters
- `src/churn/data.py`: deterministic synthetic data generator
- `src/churn/prepare.py`: removes duplicates, stratified train/test split
- `src/churn/features.py`: features and model as one scikit-learn pipeline
  (imputation and encoding are learned on train only, so there's no leakage or skew)
- `src/churn/train.py`: fits, evaluates (ROC AUC, accuracy, baseline), saves the model

`data/` and `models/` are generated and not committed.
