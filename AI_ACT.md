# AI Act assessment of three use cases

Written on 2026-12-16 for the Lab 4.4 exercise. The regulation and its guidance are still
evolving: this assessment must be reviewed by the legal or compliance team and revisited
at each major release.

## 1. TelcoNova churn model (this project)

- **What it does:** ranks existing customers by risk of leaving, so the retention team
  chooses whom to call. A person makes every call and every offer.
- **Release strategy:** shadow first for a new feature set, then a canary with sticky
  assignment (`src/churn/router.py`). Guardrails: error rate and latency of the canary,
  share of predicted churners, and the retention rate of called customers against a
  control group.
- **AI Act risk level:** most likely **minimal risk** (marketing analytics, no decision
  with legal or similarly significant effect, human in the loop).
- **Main measures:** GDPR applies fully (purpose limitation, minimisation, retention,
  pseudonymised ids); check that seniors are not treated less favourably
  (`test_equal_opportunity_for_seniors`); model card and monitoring kept up to date.

## 2. TelcoNova credit check

- **What it does:** decides whether a new customer can get a phone on a 24-month
  instalment plan.
- **Release strategy:** shadow against the current rules first, then a canary with human
  review of every refusal.
- **AI Act risk level:** **high risk** (creditworthiness assessment of natural persons).
- **Main measures:** risk management system, data governance, technical documentation,
  logging of decisions, human oversight, explanations to applicants, accuracy and
  robustness testing, and GDPR Article 22 safeguards (right to human intervention and
  to contest the decision).

## 3. Recruiting start-up: CV ranking

- **What it does:** ranks CVs; the top 10 % are invited to an interview.
- **Release strategy:** shadow mode with a fairness audit per protected group before any
  use; human review of every rejection; continuous monitoring of selection rates per
  group.
- **AI Act risk level:** **high risk** (employment and recruitment). Historical hiring
  data often encodes discrimination.
- **Main measures:** all high-risk obligations, transparency to candidates, bias audits
  before and after release. Deciding not to deploy is a valid outcome if the audit
  cannot show fair selection rates.
