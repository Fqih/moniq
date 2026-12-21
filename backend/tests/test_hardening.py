import logging

import pytest
from sqlalchemy import text

from app.db import make_engine
from tests.conftest import PASSWORD


@pytest.mark.parametrize("origin", ["https://evil.example", "http://moniq.example.com", "null", ""])
def test_post_with_wrong_origin_403(api, origin):
    r = api.post("/api/v1/auth/login", json={"password": PASSWORD}, headers={"Origin": origin})
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "forbidden_origin"
    assert "set-cookie" not in r.headers


def test_post_without_origin_403(api):
    api.headers.pop("Origin", None)
    r = api.post("/api/v1/auth/login", json={"password": PASSWORD})
    assert r.status_code == 403


def test_origin_checked_before_auth_and_for_all_unsafe_methods(authed):
    for m in ("post", "put", "patch", "delete"):
        r = getattr(authed, m)("/api/v1/transactions", headers={"Origin": "https://evil.example"})
        assert r.status_code == 403, m


def test_get_needs_no_origin(authed):
    authed.headers.pop("Origin", None)
    assert authed.get("/api/v1/accounts").status_code == 200


def test_origin_with_trailing_slash_in_env_still_matches(api):
    # APP_ORIGIN dinormalisasi tanpa slash akhir (config); browser tidak mengirim slash
    assert api.post("/api/v1/auth/login", json={"password": PASSWORD}).status_code == 200


@pytest.mark.parametrize("method,path", [
    ("get", "/api/v1/accounts"), ("get", "/api/v1/categories"), ("get", "/api/v1/transactions"),
    ("post", "/api/v1/transactions"), ("post", "/api/v1/auth/logout"),
])
def test_anonymous_gets_401_everywhere_except_login(api, method, path):
    kw = {"json": {}} if method == "post" else {}
    r = getattr(api, method)(path, **kw)
    assert r.status_code in (401, 405), (path, r.status_code)
    if r.status_code == 401:
        assert r.json()["error"]["code"] == "unauthenticated"


def test_all_api_responses_no_store(authed):
    for r in (
        authed.get("/api/v1/accounts"),
        authed.get("/api/v1/nope"),  # 404
        authed.post("/api/v1/transactions", json={}),  # 422
        authed.post("/api/v1/auth/login", json={"password": "salah"}),  # 401
        authed.post("/api/v1/auth/login", json={"password": "x"}, headers={"Origin": "https://evil.example"}),  # 403
    ):
        assert r.headers["cache-control"] == "no-store", r.status_code


def test_health_outside_api_prefix(api):
    assert api.get("/health").status_code == 200
    assert api.get("/api/v1/health").status_code == 404


def test_logs_have_metadata_only_no_amounts(authed, caplog, db):
    caplog.set_level(logging.DEBUG)
    r = authed.post("/api/v1/transactions", json={"amount": 8765432, "account_id": 2, "merchant": "RahasiaMerchant", "note": "RahasiaCatatan"})
    assert r.status_code == 201
    authed.post("/api/v1/transactions", json={"amount": "8765433", "account_id": 2})  # 422
    text_log = caplog.text
    for secret in ("8765432", "8765433", "RahasiaMerchant", "RahasiaCatatan", PASSWORD):
        assert secret not in text_log
    assert "POST /api/v1/transactions 201" in text_log
    assert "POST /api/v1/transactions 422" in text_log


def test_engine_hides_sql_parameters_in_errors():
    eng = make_engine("postgresql+psycopg://u:p@localhost:1/x")
    assert eng.hide_parameters is True
