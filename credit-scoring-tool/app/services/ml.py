"""Educational logistic regression trained only on simulated repayment outcomes."""
from functools import lru_cache

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from app.schemas.scoring import ScoreInput

MODEL_VERSION = "synthetic-logistic-v1"
SEED = 42


def synthetic_data(n=4000):
    rng = np.random.default_rng(SEED)
    x = np.column_stack((rng.poisson(1.2, n).clip(0, 20), rng.uniform(0, 100, n),
                         rng.uniform(0, 20, n), rng.poisson(2, n).clip(0, 50),
                         rng.uniform(0, 3, n)))
    missed, utilisation, age, inquiries, debt_ratio = x.T
    # Simulated outcome probabilities, independent of the weighted score rules.
    logit = -3 + .7 * missed + .025 * utilisation - .07 * age + .12 * inquiries + .8 * debt_ratio
    y = rng.binomial(1, 1 / (1 + np.exp(-logit)))
    return x, y


@lru_cache(maxsize=1)
def trained_model():
    x, y = synthetic_data()
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=.25, random_state=SEED, stratify=y)
    model = make_pipeline(StandardScaler(), LogisticRegression(random_state=SEED))
    model.fit(x_train, y_train)
    predicted = model.predict(x_test)
    probabilities = model.predict_proba(x_test)[:, 1]
    metrics = {"accuracy": float(accuracy_score(y_test, predicted)),
               "precision": float(precision_score(y_test, predicted, zero_division=0)),
               "recall": float(recall_score(y_test, predicted, zero_division=0)),
               "f1": float(f1_score(y_test, predicted, zero_division=0)),
               "roc_auc": float(roc_auc_score(y_test, probabilities)),
               "test_samples": len(y_test)}
    return model, metrics


def predict_risk(payload: ScoreInput):
    features = [[payload.missedPayments12m, payload.utilisationPct, payload.creditAgeYears,
                 payload.hardInquiries12m, min(payload.totalDebt / payload.annualIncome, 3.0)]]
    model, _ = trained_model()
    return {"model_version": MODEL_VERSION,
            "simulated_risk_probability": float(model.predict_proba(features)[0, 1])}
