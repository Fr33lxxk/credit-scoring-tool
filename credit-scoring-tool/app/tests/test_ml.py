import math

import numpy as np

from app.schemas.scoring import ScoreInput
from app.services.ml import predict_risk, synthetic_data, trained_model
from app.tests.test_api import SCORE_INPUT, auth, client


def test_reproducible_data_and_evaluation():
    x, y = synthetic_data()
    other_x, other_y = synthetic_data()
    assert np.array_equal(x, other_x) and np.array_equal(y, other_y)
    assert x.shape == (4000, 5) and set(y) == {0, 1}
    _, metrics = trained_model()
    assert metrics['test_samples'] == 1000
    assert all(0 <= metrics[key] <= 1 for key in ('accuracy', 'precision', 'recall', 'f1', 'roc_auc'))
    assert metrics['roc_auc'] > .65  # sanity check on synthetic labels, not real validation


def test_risk_direction_and_extreme_input():
    low = predict_risk(ScoreInput(**SCORE_INPUT))['simulated_risk_probability']
    high = predict_risk(ScoreInput(**{**SCORE_INPUT, 'missedPayments12m': 5, 'utilisationPct': 95}))['simulated_risk_probability']
    extreme = predict_risk(ScoreInput(**{**SCORE_INPUT, 'annualIncome': 1e-300, 'totalDebt': 1e300}))['simulated_risk_probability']
    assert 0 <= low < high <= 1
    assert math.isfinite(extreme) and 0 <= extreme <= 1


def test_ml_integration_and_history(client):
    headers = auth(client, 'ml@example.com')
    result = client.post('/score/calculate', json=SCORE_INPUT, headers=headers)
    assert result.status_code == 200
    body = result.json()
    assert body['score'] == 908
    assert body['ml'] == predict_risk(ScoreInput(**SCORE_INPUT))
    assert client.get('/history', headers=headers).json()[0]['results'] == body
    assert client.get('/').text.count('id="comparison-ml"') == 1
