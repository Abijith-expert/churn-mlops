# churn-mlops

Predicts which customers of a telecom operator will cancel next month, so that the
retention team can call the riskiest ones (about 300 calls a week for 5 000 customers).
The model started as a notebook (`notebooks/churn_notebook.ipynb`) and is now a
reproducible, tested, versioned, served, monitored and retrained system
(aivancity Advanced MLOps course).

**Start with the design note: [DESIGN.md](DESIGN.md).**

| Document | Content |
|---|---|
| [DESIGN.md](DESIGN.md) | Problem, architecture, key decisions, results, risks, next steps |
| [MODEL_CARD.md](MODEL_CARD.md) | The served model (version 3): intended use, data, metrics, limits |
| [READINESS.md](READINESS.md) | Production readiness review, with evidence for each area |
| [AI_ACT.md](AI_ACT.md) | EU AI Act assessment of three use cases |
| [grafana_screenshots/](grafana_screenshots/) | Monitoring stack with live traffic: drift, alert, retrained model |

## Requirements

- [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 from `.python-version`)
- Docker, for the serving image and the monitoring stack
- `make` (optional: the commands without make are given below)

## Run it

| Step | With make | Without make |
|---|---|---|
| Install | `make install` | `uv sync --extra train` |
| Data (current version, data-v2) | | `uv run python -m churn.data --n 5000 --seed 2026 --drift 1.0 --out data/raw/customers.csv` |
| Pipeline: prepare, train, evaluate with the quality gate | `make pipeline` | `uv run dvc repro` then `uv run dvc metrics show` |
| Tests | `make test` | `uv run pytest` |
| Lint | `make lint` | `uv run ruff check .` and `uv run ruff format --check .` |

The generated data has the same hash as `data/raw/customers.csv.dvc`, and the pipeline gives:

```
roc_auc 0.8714   f1 0.6633   precision 0.6961   recall 0.6334   accuracy 0.8
```

A second `uv run dvc repro` does nothing: every stage is cached. `make data` generates the
first export instead (data-v1, Git tag `data-v1`).

### Serve and monitor

- API with the model just trained, then open http://localhost:8000/docs:
  `MODEL_PATH=models/model.joblib uv run uvicorn churn.api:app --port 8000`
  (PowerShell: `$env:MODEL_PATH="models/model.joblib"; uv run uvicorn churn.api:app --port 8000`)
- Model registry (MLflow): `make register`, `make promote`, `make export` (exports `@champion`
  to `models/champion`), `make mlflow-ui`
- Monitoring stack with the champion: `make up` (API http://localhost:8000, Prometheus
  http://localhost:9090, Grafana http://localhost:3000), `make down` to stop it. Send traffic with
  `uv run python -m churn.simulate --n 300 --drift 1.0`.

## Layout

| Path | Role |
|---|---|
| `params.yaml` | every parameter that changes a result: seed, split, model, quality gate, business values |
| `dvc.yaml`, `dvc.lock` | the pipeline `prepare → train → evaluate` and the hashes of its data, model and metrics |
| `src/churn/` | `data`, `schema` (data contract), `settings`, `features`, `prepare`, `train` (MLflow), `evaluate`, `tune` (Optuna), `business`, `explain`, `registry`, `stats` (paired bootstrap), `api` (FastAPI), `batch`, `simulate`, `monitoring` (drift), `router` (canary) |
| `tests/` | data, property-based, model, business, explanation, API, monitoring and router tests |
| `Dockerfile`, `docker-compose.yml` | serving image; API + Prometheus + Grafana stack |
| `.github/workflows/ci.yml` | CI: quality → train (quality gate) → image published to GitHub Packages |
| `k8s/`, `loadtest/` | Kubernetes deployment with autoscaling; Locust and in-cluster load tests |
| `monitoring/` | Prometheus configuration, alert and recording rules, Grafana dashboard |
| `docs/drift-check.workflow.yml` | design of the weekly drift check |

The data and `models/model.joblib` are generated: DVC tracks them, Git does not.
