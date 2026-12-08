"""API D 測試。

一般測試把 Google 驗證和資料庫換成假的，不連網路。
最後一個測試會真的連 Neon，只在設定 RUN_DB_TESTS=1 時執行，
而且整段在交易裡跑完就 rollback，不會在共用資料庫留下資料。
"""
import os

import jwt
import psycopg
import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app
from app.services import auth

client = TestClient(app)

IDENTITY = auth.GoogleIdentity(sub="google-sub-123", email="cat@example.com", name="測試貓", picture_url=None)


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setattr(config, "GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")
    monkeypatch.setattr(config, "JWT_SECRET", "test-secret-that-is-long-enough-for-hs256-ok")
    monkeypatch.setattr(config, "JWT_EXPIRES_SECONDS", 3600)


@pytest.fixture
def fake_google_and_db(monkeypatch, configured):
    monkeypatch.setattr(auth, "verify_google_token", lambda token: IDENTITY)
    monkeypatch.setattr(
        auth,
        "upsert_user",
        lambda identity: {"id": 42, "email": identity.email, "name": identity.name, "picture_url": None},
    )


def login(token="fake-id-token"):
    return client.post("/api/auth/google", json={"id_token": token})


def test_login_success_returns_contract_shape(fake_google_and_db):
    res = login()
    assert res.status_code == 200
    body = res.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 3600
    assert body["user"] == {"id": 42, "email": "cat@example.com", "name": "測試貓", "picture_url": None}


def test_access_token_carries_database_user_id(fake_google_and_db):
    token = login().json()["access_token"]
    payload = jwt.decode(token, config.JWT_SECRET, algorithms=[auth.JWT_ALGORITHM])
    assert payload["sub"] == "42"  # 是資料庫的 id，不是 Google 的 sub
    assert payload["exp"] - payload["iat"] == 3600


def test_invalid_google_token_is_401(monkeypatch, configured):
    def reject(token):
        raise auth.InvalidGoogleToken("bad")

    monkeypatch.setattr(auth, "verify_google_token", reject)
    res = login()
    assert res.status_code == 401
    assert "bad" not in res.json()["detail"]  # 不把內部錯誤細節回給前端


def test_real_verifier_rejects_garbage_token(configured):
    # 用真的 google-auth 驗證一串亂碼，應在本機就判定無效，不會進到資料庫
    assert login("not-a-real-jwt").status_code == 401


def test_missing_client_id_is_503(monkeypatch, configured):
    monkeypatch.setattr(config, "GOOGLE_CLIENT_ID", "")
    res = login()
    assert res.status_code == 503
    assert "GOOGLE_CLIENT_ID" in res.json()["detail"]


def test_missing_jwt_secret_is_503(monkeypatch, fake_google_and_db):
    monkeypatch.setattr(config, "JWT_SECRET", "")
    res = login()
    assert res.status_code == 503
    assert "JWT_SECRET" in res.json()["detail"]


def test_database_error_is_503(monkeypatch, configured):
    monkeypatch.setattr(auth, "verify_google_token", lambda token: IDENTITY)

    def broken_db(identity):
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr(auth, "upsert_user", broken_db)
    res = login()
    assert res.status_code == 503
    assert res.json()["detail"] == "資料庫暫時連不上，請稍後再試"


def test_empty_token_is_422(configured):
    assert client.post("/api/auth/google", json={"id_token": ""}).status_code == 422


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="需要連 Neon，設定 RUN_DB_TESTS=1 才執行")
def test_upsert_sql_on_real_database_then_rollback():
    from app.database import connect

    params = {"sub": "pytest-rollback-sub", "email": "a@example.com", "name": "第一次", "picture_url": None}
    with connect() as conn:
        try:
            first = conn.execute(auth.UPSERT_USER_SQL, params).fetchone()
            second = conn.execute(
                auth.UPSERT_USER_SQL, {**params, "email": "b@example.com", "name": "改名後"}
            ).fetchone()
            count = conn.execute("SELECT count(*) FROM users WHERE google_sub = %s", (params["sub"],)).fetchone()[0]
        finally:
            conn.rollback()  # 不留下任何測試資料

    assert first[0] == second[0]  # 同一個 Google 帳號第二次登入，id 不變
    assert second[1:3] == ("b@example.com", "改名後")  # 資料有更新
    assert count == 1  # 沒有重複建立
