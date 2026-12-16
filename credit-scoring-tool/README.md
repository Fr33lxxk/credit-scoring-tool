# Credit Scoring Tool

A full-stack educational web application for calculating and explaining a rule-based credit score. Originally developed as part of a BSc Software Engineering final-year project at the University of Leicester, this portfolio edition is based on a recovered earlier backend snapshot.

## Features

- Responsive, dependency-free HTML, CSS and JavaScript dashboard, served by FastAPI.
- Registration, sign-in, score gauge, factor breakdown, model insights and saved score trends.
- Example financial inputs for a quick demonstration.
- Side-by-side rule-based score and simulated adverse repayment probability.

- FastAPI endpoints with interactive OpenAPI documentation.
- Account registration, Argon2id password hashing and expiring JWT authentication.
- A weighted scoring engine with five financial factors, score bands, factor contributions and recommendations.
- Private, per-account score history persisted in SQLite using SQLAlchemy.
- Automated unit and API integration tests.

**Educational demonstration only.** The scoring rules are illustrative, not validated lending criteria or a real credit bureau score. Use synthetic data only. The frontend in this edition was newly built from the recovered backend. The later university machine-learning prototype has not been recovered; V0.4.0 introduces a new, reproducible logistic regression demonstration.

## Screenshots

![Login screen](docs/login.png)

![Credit dashboard with synthetic example assessments and model comparison](docs/overview.png)

[Full dashboard](docs/dashboard.png) · [Mobile layout](docs/mobile.png)

## Quick start

Requires Python 3.13 (the version used for verification). Clone the repository and enter its `credit-scoring-tool` subdirectory, or open the extracted project directory in a terminal.

### Windows (PowerShell)

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:JWT_SECRET = (.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))")
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

### Linux / macOS

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
export JWT_SECRET="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(48))')"
.venv/bin/python -m uvicorn main:app --reload
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) for the web application. Register a demo account, sign in, select **Use example data** and click **Calculate & save**. The sample score is 908. Change an input and calculate again to see the trend. Swagger UI remains available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). The `/health` endpoint should return `{"status":"ok"}`.

The API requires a random `JWT_SECRET` of at least 32 bytes before starting. Keep it private; changing it invalidates issued tokens. A fresh SQLite database (`credit_scoring.db`) is created automatically. Optionally set `DATABASE_URL` to a different SQLite URL before launch.

## Try the API

In Swagger UI:

1. Register using `POST /auth/register` with a synthetic email such as `demo@example.com` and a unique password of at least eight characters.
2. Log in using `POST /auth/login` with the same JSON fields (`email`, `password`). Copy the returned `access_token`.
3. Click **Authorize** and paste the token (without the `Bearer` prefix).
4. Execute `POST /score/calculate` with the example below.
5. Execute `GET /history` to retrieve your account's saved reports.

| Method | Endpoint | Authentication | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | No | Service health |
| POST | `/auth/register` | No | Create an account |
| POST | `/auth/login` | No | Issue a 60-minute access token |
| POST | `/score/calculate` | Bearer JWT | Calculate and save a report |
| GET | `/history?limit=10` | Bearer JWT | View your own latest reports (1–100) |

Example scoring request (synthetic data):

```json
{
  "missedPayments12m": 0,
  "utilisationPct": 20,
  "creditAgeYears": 5,
  "hardInquiries12m": 1,
  "annualIncome": 30000,
  "totalDebt": 2000
}
```

The response contains a score of **908 / 1000**, an **Excellent** band, factor subscores, weighted points and recommendations.

## Machine learning (V0.4.0)

The original weighted score is unchanged. The `/score/calculate` response now includes an `ml` object with the model version and simulated adverse repayment probability (0–1). It is saved alongside the rule-based result in the existing report JSON; no database migration is needed. Earlier reports display no ML estimate.

The logistic regression pipeline standardises five features: missed payments, utilisation, credit age, hard enquiries and total debt divided by annual income. The debt ratio is capped at 3 for ML inference. Training uses 4,000 simulated profiles and stochastic outcomes from a specified logistic probability formula, not real borrower records or labels derived from the weighted score. A fixed seed and stratified 75/25 split make the experiment reproducible. The model is fitted once per process on first use and cached in memory; no downloaded model file is required.

Held-out synthetic test set (1,000 samples), threshold 0.5:

| Metric | Value |
| --- | ---: |
| Accuracy | 0.720 |
| Precision | 0.721 |
| Recall | 0.666 |
| F1 | 0.692 |
| ROC-AUC | 0.797 |

Reproduce the evaluation from the project directory:

```bash
python -c "from app.services.ml import trained_model; print(trained_model()[1])"
```

The rule score and probability have different scales and are not interchangeable. The synthetic training distribution is narrower than some accepted form inputs; extrapolated estimates and the clipped debt ratio are limitations. These metrics measure recovery of simulated relationships, not real-world predictive validity, calibration, fairness or lending suitability. Do not use the model to make credit decisions.

## Scoring methodology

| Factor | Weight |
| --- | ---: |
| Payment history | 35% |
| Credit utilisation | 30% |
| Credit history length | 15% |
| Recent hard inquiries | 10% |
| Affordability (debt relative to annual income) | 10% |

Each factor is scored using the original threshold rules on a scale of 0–100. The weighted total is multiplied by ten and rounded to produce the final score. Individual point contributions are rounded independently and can differ slightly from the final total. The implemented score bands are Poor (0–499), Fair (500–649), Good (650–799) and Excellent (800–1000).

## Project structure

```text
app/
  api/          Authentication, scoring and history routes
  core/         Password hashing and token validation
  db/           SQLite connection and request-scoped sessions
  models/       User and score report models
  schemas/      Request validation and token response
  services/     Rule-based scoring engine and synthetic logistic regression
  tests/        Scoring unit tests and API integration tests
  static/       Dashboard HTML, CSS and vanilla JavaScript
docs/           Screenshots using synthetic data
scripts/        Optional browser integration smoke test
main.py         Application entry point
requirements.txt
requirements-dev.txt
```

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Use the Python interpreter in your virtual environment (on Windows, `.\.venv\Scripts\python.exe`; on Linux/macOS, `.venv/bin/python`) if it is not activated. Integration tests use temporary SQLite databases and test-only keys. They do not need a manually configured secret or an external server.

### Optional browser integration test

The regular pytest suite requires no browser. To run the additional browser smoke test on a development machine, install Playwright separately:

```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/browser_smoke.py
```

This launches a temporary local server with a disposable database, verifies registration, login, calculations, trend and history, account isolation, sign-out, expired-session handling and mobile overflow. It never writes to the normal application database. For environments that disallow browser network navigation, `python scripts/browser_smoke.py --in-process` renders the same HTML/CSS/JS and bridges requests to FastAPI's TestClient. The latter was the verified browser mode for this release; live browser navigation and enforcement of response headers still need a local check. The pytest suite checks the static routes and document security headers.

## Scope and security notes

The frontend stores the JWT only in JavaScript memory, rather than browser storage, so a refresh or sign-out requires login again. Sign-out discards the client token but does not revoke a previously issued token on the server. Assets are served locally with no external charting or UI libraries. The application document has a restrictive Content Security Policy. The history chart displays the 20 most recent assessments in order, not on a proportional time axis. Financial inputs use GBP in the interface; the backend uses a ratio of debt to annual income, not currency conversion.


This version intentionally starts with a new database. The recovered database has no reliable report ownership information; do not copy it into this project or attempt to infer which account owns historical reports. Previous password hashes are not migrated. The ZIP excludes the original `.git` directory, personal data, virtual environment and university template files. Preserve the original archive separately.

Before deploying beyond a local demonstration, add HTTPS, login rate limiting, account recovery and token revocation as appropriate, review dependencies and privacy requirements, and evaluate the security and scoring model independently. No production security certification or real-world model validation is claimed. Check university publication and intellectual property rules before making the repository public.
