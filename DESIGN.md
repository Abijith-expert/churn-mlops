# Design note: churn-mlops

Capstone of the aivancity Advanced MLOps course. Author: Abijith Palakkal Godson.
Status on 2026-12-18: model `churn-classifier` version 3 is `@champion` and served by the API.

## 1. Problem and constraints

TelcoNova's retention team can call **about 300 customers a week out of 5 000**. Each call
costs 5 €, and a churner who is called and stays is worth 300 € a year (30 % accept the
offer). The job of the system is therefore to **rank** customers by risk of cancelling next
month, not to label them: the business value sits in the top of the list.

The starting point was a notebook left by a data scientist who had left: no lock file, no
tests, no versioned data, no way to rebuild the model or to know when it stops working.

Design constraints taken from that situation:

- **Reproducible:** any model must be rebuildable from a commit.
- **Safe to change:** a worse model must not reach production, and a bad release must be
  reversible in minutes.
- **Observable:** we must notice when the world changes (prices, offers) before the
  retention team does.
- **Responsible:** customer data is personal data, and a human makes every call.

## 2. Architecture

```
CRM export ──> data contract ──> DVC pipeline ──> MLflow run ──> registry
 (DVC, tagged)   (pandera)       prepare/train/     (params,       @champion
                                 evaluate + gate     metrics,       @challenger
                                                     model)         @legacy
                                                                       │ export
                                                                       v
 GitHub Actions: quality ─> train (gate) ─> image ──> ghcr.io ──> FastAPI service
                                                                  (Docker, Kubernetes,
                                                                   canary router)
                                                                       │ /metrics
                                                                       v
          retrain on new data  <── drift report  <── Prometheus + Grafana + alerts
```

| Layer | Choice | Where |
|---|---|---|
| Environment | uv with a lock file, Python pinned | `pyproject.toml`, `uv.lock`, `.python-version` |
| Configuration | one `params.yaml`, validated with Pydantic | `src/churn/settings.py` |
| Data quality | pandera contract: fail fast in training, quarantine rows at scoring | `src/churn/schema.py` |
| Data versions | DVC with a remote; tags `data-v1`, `data-v2`; branch `new-export` | `data/raw/customers.csv.dvc` |
| Pipeline | DVC stages `prepare → train → evaluate`, cached, with a quality gate | `dvc.yaml`, `dvc.lock` |
| Tracking | MLflow runs with params, CV and test metrics, dataset, model | `src/churn/train.py` |
| Selection | Optuna study (20 nested trials) chose logistic regression over random forest | `src/churn/tune.py` |
| Promotion | registry aliases; paired bootstrap on the same data before any promotion | `src/churn/registry.py`, `src/churn/stats.py` |
| Serving | FastAPI: validated contract, `/predict` `/model` `/health` `/metrics`, request ids, optional API key, shadow model | `src/churn/api.py` |
| Batch | weekly scoring with quarantine, sorted call list | `src/churn/batch.py` |
| Packaging | multi-stage image, non-root user, healthcheck, no training tools, `pip-audit` | `Dockerfile` |
| CI/CD | 3 jobs: quality → train (gate) → image to GitHub Packages; `main` protected | `.github/workflows/ci.yml` |
| Scaling | Locust load test; Kubernetes Deployment, probes, HPA 2–6 pods at 70 % CPU, `maxUnavailable: 0`, 5 s preStop | `loadtest/`, `k8s/` |
| Monitoring | Prometheus, Grafana dashboard, alerts `ApiDown`, `HighLatencyP95`, `ChurnRateShift`, recording rules | `monitoring/`, `docker-compose.yml` |
| Drift | PSI per feature (KS/χ² for information), dataset drift at 25 % of features, real ROC AUC when labels exist | `src/churn/monitoring.py` |
| Release | canary router with sticky SHA-256 buckets and automatic rollback | `src/churn/router.py` |
| Governance | model card, readiness review, AI Act assessment | `MODEL_CARD.md`, `READINESS.md`, `AI_ACT.md` |

## 3. Key decisions and why

1. **Logistic regression, not random forest.** The Optuna study found it as good or better
   (+0.014 test ROC AUC on data-v1), and it is faster to serve, easier to explain and
   better calibrated. Simplicity wins when the score is a tie.
2. **Rank under capacity rather than tune the threshold.** With 60 calls per 1 000 customers,
   the team calls the highest probabilities whatever the threshold. The business report
   shows it: calling everyone above 0.18 would earn 20 210 € but needs 584 calls; the
   60 calls the team can make earn 4 380 € at 87 % precision. So the 0.4 threshold pull
   request was a non-decision, and the metric that matters is ROC AUC (the ranking).
3. **A quality gate inside the pipeline, enforced by CI and branch protection.** The pipeline
   fails below ROC AUC 0.75. Pull request #4 (gate at 0.95) failed the `train` check and
   GitHub refused the merge. No image is built from a model that failed the gate.
4. **Promote with evidence, not with one number.** A challenger replaces the champion only if
   a paired bootstrap on the same recent labelled data gives a positive interval. Rollback
   is one alias move.
5. **Fail fast for training, quarantine for scoring.** Training on bad data must stop;
   a weekly call list must still be produced, so invalid rows are set aside with a reason.
6. **Monitor symptoms first, drift second.** The `ChurnRateShift` alert watches the share of
   predicted churners, which moves before labels arrive. The drift report then explains why.
7. **Human decides on retraining.** The drift check opens an issue rather than retraining by
   itself; the scheduled workflow stays a design (`docs/drift-check.workflow.yml`) until a
   shared registry and data platform exist.

## 4. Results

| What | Result |
|---|---|
| Reproducibility | `uv run dvc repro` gives the same metrics on every run; a second run does nothing |
| Model v3 (test set of data-v2) | ROC AUC **0.871**, precision 0.70, recall 0.63, CV ROC AUC 0.876 |
| Calibration | Brier score 0.139, expected calibration error 0.041 |
| Tests | 61 tests: data, properties (Hypothesis), model behaviour and slices, API, monitoring, router |
| CI | `ci` green on `main`; a failing gate blocks the merge |
| Capacity | one container ≈ 80 req/s at 30 users, 0 failures, p95 ≈ 130 ms |
| Drift detection | week 7 (normal): no drift; week 8 (price increase): drift on `monthly_charges` (PSI 0.37) and `support_calls` (PSI 0.43), 29 % of features drifted, ROC AUC fell to 0.796 |
| Retraining | v3 trained on data-v2: ROC AUC 0.894 vs 0.796 on the week after the increase; bootstrap interval [+0.062, +0.137]; drift report with v3 on that week is clean |

Week 9 (milder drift) flagged only `monthly_charges` (PSI 0.23, 14 % of features), below the
25 % dataset-drift threshold: one reason to watch real performance with labels as well as PSI.

## 5. Risks and limits (from `READINESS.md`)

- **Nobody is paged.** Alerts fire in Prometheus, but there is no Alertmanager or on-call rota.
- **No scheduled drift check.** The weekly workflow is a design sketch, not active.
- **Rolling update not proven at scale.** On the laptop's kind cluster, memory ran out under
  in-cluster load; the preStop pause is in place but must be re-tested on a real cluster.
- **Local registry.** MLflow runs in a local SQLite file; a team needs a shared tracking server.
- **Fairness of v3.** The senior slice and equal-opportunity tests pass, but a fuller review
  of v3 and a DPIA (GDPR) are still to do.
- **Trained on one market.** v3 learned the post-increase market only; `@legacy` (v2) stays in
  the registry so a rollback is one alias move if prices change again.

## 6. Next steps

1. Alertmanager with a real receiver, and an on-call owner.
2. Shared MLflow server and object storage for DVC; then activate the weekly drift check.
3. Re-run the zero-failure rollout on a cluster with enough memory.
4. Measure the real effect of calls with a control group, not only ROC AUC.
5. DPIA and legal review of `AI_ACT.md`.

## Appendix: demo script (about 8 minutes)

1. **Rebuild** – `make install && uv run dvc repro` → stages are cached, metrics printed,
   gate passes. Show `uv run dvc metrics show`.
2. **Registry** – `make mlflow-ui` → runs, the 20-trial tuning study, `churn-classifier`
   versions 1–3 with `@champion` on v3.
3. **Serve** – `make up` → open `localhost:8000/docs`, send one valid and one invalid
   customer (422), show `/model` returns version 3.
4. **Observe** – Grafana (`localhost:3000`): requests, latency, churn share, model version;
   run `uv run python -m churn.simulate --drift 1` (drifted week) and watch `ChurnRateShift` fire in
   Prometheus (`localhost:9090/alerts`).
5. **Detect** – `uv run python -m churn.monitoring --current data/production/labeled_8.csv --model models/legacy/model.joblib`
   → drift and ROC AUC drop on the old model; clean with v3.
6. **Release safely** – start the canary router at 25 %, show the split, stop the canary API
   and show the automatic rollback with no client error.
7. **Delivery** – on GitHub: green `ci` run, image in Packages, closed PR #4 blocked by the gate.
