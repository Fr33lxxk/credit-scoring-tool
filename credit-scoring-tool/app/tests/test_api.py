from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

import main
from app.core.auth import get_secret
from app.core.security import verify_password
from app.db.session import get_db
from app.models.user import User

SCORE_INPUT = {
    "missedPayments12m": 0, "utilisationPct": 20, "creditAgeYears": 5,
    "hardInquiries12m": 1, "annualIncome": 30000, "totalDebt": 2000,
}
PASSWORD = "a-long-test-password"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-only-key-" * 4)
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}",
                           connect_args={"check_same_thread": False})
    monkeypatch.setattr(main, "engine", engine)

    def test_db():
        with Session(engine) as db:
            yield db

    main.app.dependency_overrides[get_db] = test_db
    try:
        with TestClient(main.app) as test_client:
            yield test_client
    finally:
        main.app.dependency_overrides.clear()
        engine.dispose()


def register(client, email):
    return client.post("/auth/register", json={"email": email, "password": PASSWORD})


def login(client, email, password=PASSWORD):
    return client.post("/auth/login", json={"email": email, "password": password})


def auth(client, email):
    assert register(client, email).status_code == 201
    response = login(client, email)
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_register_login_and_hash(client):
    response = register(client, "first@example.com")
    assert response.status_code == 201
    assert set(response.json()) == {"id", "email"}
    with Session(main.engine) as db:
        user = db.scalar(select(User))
        assert user.password_hash.startswith("$argon2id$")
        assert user.password_hash != PASSWORD
        assert verify_password(PASSWORD, user.password_hash)
    assert register(client, "FIRST@example.com").status_code == 409
    assert login(client, "first@example.com", "wrong-password").status_code == 401
    assert login(client, "unknown@example.com").status_code == 401
    assert login(client, "FIRST@example.com").status_code == 200


def test_private_routes_require_authentication(client):
    assert client.get("/history").status_code == 401
    assert client.post("/score/calculate", json=SCORE_INPUT).status_code == 401
    assert client.get("/history", headers={"Authorization": "Bearer invalid"}).status_code == 401


@pytest.mark.parametrize("kind", ["expired", "wrong_key", "missing_exp", "unknown_user", "huge_subject"])
def test_invalid_tokens(client, kind):
    user_id = register(client, "first@example.com").json()["id"]
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=5)}
    key = get_secret()
    if kind == "expired":
        payload["exp"] = now - timedelta(seconds=1)
    elif kind == "wrong_key":
        key = "incorrect-test-secret-" * 3
    elif kind == "missing_exp":
        del payload["exp"]
    elif kind == "unknown_user":
        payload["sub"] = str(user_id + 100)
    else:
        payload["sub"] = str(2**100)
    token = jwt.encode(payload, key, algorithm="HS256")
    assert client.get("/history", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_scoring_and_history_are_isolated(client):
    first = auth(client, "first@example.com")
    second = auth(client, "second@example.com")
    assert client.get("/history", headers=second).json() == []
    response = client.post("/score/calculate", json=SCORE_INPUT, headers=first)
    assert response.status_code == 200
    result = response.json()
    assert result["score"] == 908
    assert result["band"] == "Excellent"
    assert len(result["subscores"]) == 5
    assert client.get("/history", headers=second).json() == []
    other = {**SCORE_INPUT, "missedPayments12m": 3}
    assert client.post("/score/calculate", json=other, headers=second).status_code == 200
    history = client.get("/history", headers=first).json()
    assert len(history) == 1
    assert history[0]["inputs"] == SCORE_INPUT
    assert history[0]["results"] == result
    assert client.get("/history", headers=second).json()[0]["inputs"] == other
    assert client.post("/score/calculate", json=other, headers=first).status_code == 200
    assert client.get("/history?limit=1", headers=first).json()[0]["inputs"] == other


def test_input_validation(client):
    response = client.post("/auth/register", json={"email": "test@example.com", "password": "short"})
    assert response.status_code == 422
    assert '"short"' not in response.text
    headers = auth(client, "first@example.com")
    for payload in ({**SCORE_INPUT, "annualIncome": 0}, {**SCORE_INPUT, "utilisationPct": 101},
                    {**SCORE_INPUT, "totalDebt": "NaN"}):
        assert client.post("/score/calculate", json=payload, headers=headers).status_code == 422
    assert client.post("/score/calculate", content='{"annualIncome":1e999}', headers={**headers, "Content-Type": "application/json"}).status_code == 422
    assert client.get("/history?limit=101", headers=headers).status_code == 422
    assert client.get("/history", headers=headers).json() == []


def test_missing_or_short_secret(monkeypatch):
    monkeypatch.delenv("JWT_SECRET", raising=False)
    with pytest.raises(RuntimeError):
        get_secret()
    monkeypatch.setenv("JWT_SECRET", "too-short")
    with pytest.raises(RuntimeError):
        get_secret()


def test_frontend_served_with_assets(client):
    page = client.get('/')
    assert page.status_code == 200
    assert 'text/html' in page.headers['content-type']
    assert "default-src 'self'" in page.headers['content-security-policy']
    assert 'no-store' in page.headers['cache-control']
    assert 'id="score-form"' in page.text
    for path in ['/static/styles.css', '/static/app.js', '/docs']:
        assert client.get(path).status_code == 200
