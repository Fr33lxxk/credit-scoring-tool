# Credit Scoring Tool

[![Tests](https://github.com/Fr33lxxk/credit-scoring-tool/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Fr33lxxk/credit-scoring-tool/actions/workflows/tests.yml)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB)](https://www.python.org/)
[![Release v0.4.0](https://img.shields.io/badge/release-v0.4.0-08796f)](https://github.com/Fr33lxxk/credit-scoring-tool/releases/tag/v0.4.0)

A full-stack educational fintech application that explains how financial factors affect an illustrative credit score and compares that score with a simulated repayment-risk estimate.

Originally a BSc Software Engineering final-year project at the University of Leicester, this portfolio edition extends a recovered backend with a responsive interface, user-isolated assessment history, automated tests and a reproducible machine learning experiment. The recovered project was subsequently developed with AI assistance.

![Credit dashboard with weighted score, factor breakdown and machine learning comparison](credit-scoring-tool/docs/overview.png)

[Full dashboard](credit-scoring-tool/docs/dashboard.png) · [Login screen](credit-scoring-tool/docs/login.png) · [Mobile layout](credit-scoring-tool/docs/mobile.png) · [Technical documentation](credit-scoring-tool/README.md)

## Highlights

- **Explainable scoring:** a weighted 0–1,000 score, factor contributions and model-generated recommendations.
- **Machine learning:** logistic regression trained on simulated repayment outcomes, displayed alongside the weighted model.
- **Account security:** Argon2id password hashing, expiring JWTs and private per-account assessment history.
- **Full-stack integration:** responsive dashboard, REST endpoints, SQLite persistence and interactive Swagger documentation.
- **Engineering practices:** input validation, unit and API integration tests, optional browser smoke tests and GitHub Actions CI.

## Quick start

Requires Python 3.13 and Git. Run from PowerShell on Windows:

```powershell
git clone https://github.com/Fr33lxxk/credit-scoring-tool.git
cd credit-scoring-tool/credit-scoring-tool
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:JWT_SECRET = (.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))")
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Open <http://127.0.0.1:8000/>. Create a fictional account, sign in, select **Use example data**, then **Calculate & save**. The example returns a rule score of **908/1,000 (Excellent)** and a simulated adverse repayment probability of approximately **6.7%**. Change missed payments to explore the effect, then save another assessment to see the trend.

Interactive API documentation: <http://127.0.0.1:8000/docs>. For Linux/macOS setup and API examples, see the [technical guide](credit-scoring-tool/README.md#quick-start).

## Architecture

```text
HTML / CSS / vanilla JavaScript
              │ REST / JSON
           FastAPI
       ┌──────┼──────────┐
   JWT auth  Scoring    History
              │          │
       Weighted rules    │
       Logistic model    │
              └────┬─────┘
              SQLAlchemy
                 SQLite
```

Python · FastAPI · SQLAlchemy · SQLite · NumPy · scikit-learn · HTML · CSS · JavaScript · pytest

## Machine learning experiment

A seeded generator creates 4,000 synthetic profiles and stochastic outcomes. A stratified split reserves 1,000 examples for evaluation. Standardisation and logistic regression are fitted using only the training partition.

| Held-out synthetic metric | Result |
| --- | ---: |
| Accuracy | 72.0% |
| Precision | 72.1% |
| Recall | 66.6% |
| F1 score | 69.2% |
| ROC-AUC | 0.797 |

Reproduce the results from the application directory:

```powershell
.\.venv\Scripts\python.exe -c "from app.services.ml import trained_model; print(trained_model()[1])"
```

The weighted score and simulated probability have different scales and are not interchangeable. The experiment demonstrates a reproducible ML pipeline, **not real-world lending accuracy**. See [methodology and limitations](credit-scoring-tool/README.md#machine-learning-v040).

## Testing

From the inner `credit-scoring-tool` application directory:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

The V0.4.0 suite contains 19 tests. CI runs on pushes and pull requests using Python 3.13. An optional [browser smoke test](credit-scoring-tool/README.md#optional-browser-integration-test) exercises registration, sign-in, score calculation, model comparison, history and mobile layout using a disposable database.

## Scope

This application is a local educational demonstration, not a credit bureau, lending service or validated risk assessment system. Use fictional financial details only. Real-world model validation, fairness evaluation, production security controls and privacy review are outside its scope. The original university ML prototype was not recovered; the current model is a new synthetic-data demonstration.
