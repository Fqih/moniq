from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import create_app


def test_health_ok(valid_env):
    client = TestClient(create_app(load_settings(valid_env)))
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
    assert r.headers["cache-control"] == "no-store"


def test_health_not_under_api_prefix(valid_env):
    client = TestClient(create_app(load_settings(valid_env)))
    assert client.get("/api/v1/health").status_code == 404
