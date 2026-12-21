from dataclasses import replace

from app.ratelimit import LoginLimiter
from tests.conftest import PASSWORD


def test_limiter_blocks_after_max_failures_and_expires():
    now = [0.0]
    lim = LoginLimiter(max_attempts=3, window_seconds=100, clock=lambda: now[0])
    for _ in range(3):
        assert not lim.blocked("a")
        lim.fail("a")
    assert lim.blocked("a") and not lim.blocked("b")
    now[0] = 101
    assert not lim.blocked("a")


def test_success_clears_failures():
    lim = LoginLimiter(2, 100, clock=lambda: 0.0)
    lim.fail("a")
    lim.clear("a")
    lim.fail("a")
    assert not lim.blocked("a")


def test_login_429_after_five_wrong_even_with_right_password(api):
    for _ in range(5):
        assert api.post("/api/v1/auth/login", json={"password": "salah"}).status_code == 401
    r = api.post("/api/v1/auth/login", json={"password": PASSWORD})
    assert r.status_code == 429
    assert r.json()["error"]["code"] == "rate_limited"
    assert "set-cookie" not in r.headers


def test_headers_ignored_without_trusted_path(api):
    for i in range(5):
        api.post("/api/v1/auth/login", json={"password": "salah"}, headers={"CF-Connecting-IP": f"1.1.1.{i}"})
    r = api.post("/api/v1/auth/login", json={"password": "salah"}, headers={"CF-Connecting-IP": "9.9.9.9"})
    assert r.status_code == 429  # header spoof tidak membuat bucket baru


def test_trusted_header_separates_clients(api):
    s = api.app_ref.state
    s.settings = replace(s.settings, trusted_proxy_headers=True)
    for _ in range(5):
        api.post("/api/v1/auth/login", json={"password": "salah"}, headers={"CF-Connecting-IP": "1.1.1.1"})
    assert api.post("/api/v1/auth/login", json={"password": "salah"}, headers={"CF-Connecting-IP": "1.1.1.1"}).status_code == 429
    r = api.post("/api/v1/auth/login", json={"password": PASSWORD}, headers={"CF-Connecting-IP": "2.2.2.2"})
    assert r.status_code == 200
