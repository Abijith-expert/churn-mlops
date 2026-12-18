# Grafana and Prometheus screenshots

The monitoring stack (`docker compose up`: API, Prometheus, Grafana) with simulated traffic,
taken on 18 December 2026.

| File | What it shows |
|---|---|
| `01_prometheus_target_up.jpg` | Prometheus scrapes the API: the `churn-api` target is UP. |
| `02_grafana_dashboard_drift_v2.jpg` | Version 2 serving. Normal traffic first (about 21 % predicted churners), then the drifted traffic after the price increase: the predicted churn rate climbs above 35 % and the mean `monthly_charges` goes from about 62 € to 75 €. |
| `03_prometheus_alert_churnrateshift_firing.jpg` | The `ChurnRateShift` alert firing (value 0.43, threshold 0.35). |
| `04_grafana_dashboard_retrained_v3.jpg` | After the rebuild with version 3 (retrained on data-v2): the same drifted traffic gives a predicted churn rate of about 27 %, and the alert is resolved. |
