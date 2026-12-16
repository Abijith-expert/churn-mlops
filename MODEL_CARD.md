# Model card: churn-classifier v2

## Model details
Logistic regression in a scikit-learn pipeline (ratio features, scaling, one-hot
encoding). Trained on 2026-12-16 by the ML team. MLflow run `cae1a2b6...`, Git commit
`d523947`. Registry alias: `@champion`.

## Intended use
Rank existing residential customers by risk of cancelling in the next month, to help
the retention team choose which customers to call (about 300 per week).

## Out-of-scope uses
Not for pricing, credit or any decision taken automatically without a human; not for
business customers or for new customers in their first month (no history).

## Training data
CRM export of 5 000 customers (DVC tag `data-v1`), 80 % for training after removing
duplicates. Churn rate 27 %.

## Evaluation data
The remaining 20 % (1 000 customers), stratified on churn, never used for model
selection.

## Metrics
| Metric | Value |
|---|---|
| ROC AUC (test) | 0.857 |
| Precision / recall at threshold 0.5 | 0.70 / 0.52 |
| ROC AUC gap seniors vs others | about 0.01 |

## Limitations
Trained on one year of data; performance will degrade if prices, offers or the
support process change (drift monitoring in place). Probabilities are not calibrated
for business forecasting.

## Ethical considerations
Uses age group (`is_senior`): checked for performance gaps; must not lead to less
favourable offers for seniors. Customers' data is personal data (GDPR): pseudonymised
ids, access restricted.

## Owners
ML team (ml-team@telconova.example). Business owner: head of retention.
