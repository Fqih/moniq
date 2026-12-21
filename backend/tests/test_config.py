import pytest

from app.config import ConfigError, load_settings


def test_missing_required_lists_names_only(valid_env):
    env = {**valid_env, "SESSION_SECRET": ""}
    del env["APP_ORIGIN"]
    with pytest.raises(ConfigError) as exc:
        load_settings(env)
    msg = str(exc.value)
    assert "SESSION_SECRET" in msg and "APP_ORIGIN" in msg
    assert "DATABASE_URL" not in msg
    assert env["AUTH_PASSWORD_HASH"] not in msg


def test_conditional_vars_not_required(valid_env):
    s = load_settings(valid_env)
    assert s.app_origin == "https://moniq.example.com"


def test_defaults(valid_env):
    s = load_settings(valid_env)
    assert s.session_ttl_days == 30
    assert s.login_max_attempts == 5
    assert s.login_window_seconds == 900
    assert s.display_tz == "Asia/Jakarta"
    assert s.app_env == "dev"


def test_overrides_and_invalid_int(valid_env):
    assert load_settings({**valid_env, "SESSION_TTL_DAYS": "7"}).session_ttl_days == 7
    with pytest.raises(ConfigError):
        load_settings({**valid_env, "SESSION_TTL_DAYS": "abc"})


def test_origin_must_be_https_in_prod(valid_env):
    with pytest.raises(ConfigError):
        load_settings({**valid_env, "APP_ENV": "prod", "APP_ORIGIN": "http://x.test"})
