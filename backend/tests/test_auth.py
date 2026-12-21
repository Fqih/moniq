from fastapi import APIRouter, Depends

from app.auth import require_session
from tests.conftest import PASSWORD


def add_probe(client):
    r = APIRouter(prefix="/api/v1", dependencies=[Depends(require_session)])

    @r.get("/_probe")
    def probe():
        return {"ok": True}

    client.app_ref.include_router(r)


def test_login_ok_sets_cookie_with_flags(api):
    r = api.post("/api/v1/auth/login", json={"password": PASSWORD})
    assert r.status_code == 200
    c = r.headers["set-cookie"].lower()
    assert "httponly" in c and "secure" in c and "samesite=strict" in c
    assert f"max-age={30 * 86400}" in c and "path=/" in c
    assert r.headers["cache-control"] == "no-store"


def test_login_wrong_password_401_no_cookie(api):
    r = api.post("/api/v1/auth/login", json={"password": "salah"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthenticated"
    assert "set-cookie" not in r.headers


def test_login_missing_password_422(api):
    r = api.post("/api/v1/auth/login", json={})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_anonymous_request_to_protected_route_401(api):
    add_probe(api)
    r = api.get("/api/v1/_probe")
    assert r.status_code == 401
    assert r.json() == {"error": {"code": "unauthenticated", "message": "perlu login"}}


def test_session_cookie_grants_access(authed):
    add_probe(authed)
    assert authed.get("/api/v1/_probe").status_code == 200


def test_db_stores_only_token_hash(authed, db):
    token = authed.cookies.get("moniq_session").split(".")[0]
    with db.migrator.connect() as c:
        rows = c.execute(__import__("sqlalchemy").text("select token_hash from sessions")).all()
    assert len(rows) == 1 and rows[0][0] != token and token not in rows[0][0]


def test_tampered_cookie_401(authed):
    add_probe(authed)
    token, sig = authed.cookies.get("moniq_session").split(".")
    authed.cookies.clear()
    authed.cookies.set("moniq_session", f"{token}.{'0' * len(sig)}")
    assert authed.get("/api/v1/_probe").status_code == 401


def test_logout_revokes_session_server_side(authed, db):
    add_probe(authed)
    old = authed.cookies.get("moniq_session")
    assert authed.post("/api/v1/auth/logout").status_code == 200
    authed.cookies.clear()
    authed.cookies.set("moniq_session", old)  # cookie lama dipakai ulang
    assert authed.get("/api/v1/_probe").status_code == 401


def test_logout_requires_session(api):
    assert api.post("/api/v1/auth/logout").status_code == 401


def test_expired_session_401(authed, db):
    from sqlalchemy import text

    add_probe(authed)
    with db.migrator.begin() as c:
        c.execute(text("update sessions set expires_at = now() - interval '1 second'"))
    assert authed.get("/api/v1/_probe").status_code == 401


def test_secret_rotation_invalidates_cookies(authed, api):
    from dataclasses import replace

    add_probe(authed)
    api.app_ref.state.settings = replace(api.app_ref.state.settings, session_secret="y" * 32)
    assert authed.get("/api/v1/_probe").status_code == 401
