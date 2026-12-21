from collections.abc import Mapping
from dataclasses import dataclass

REQUIRED_W1 = ("DATABASE_URL", "SESSION_SECRET", "AUTH_PASSWORD_HASH", "APP_ORIGIN")


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    database_url: str
    session_secret: str
    auth_password_hash: str
    app_origin: str
    session_ttl_days: int = 30
    login_max_attempts: int = 5
    login_window_seconds: int = 900
    display_tz: str = "Asia/Jakarta"
    app_env: str = "dev"
    trusted_proxy_headers: bool = False


def _int(env: Mapping[str, str], name: str, default: int) -> int:
    raw = env.get(name, "")
    if raw == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ConfigError(f"{name} harus bilangan bulat") from None
    if value <= 0:
        raise ConfigError(f"{name} harus > 0")
    return value


def load_settings(env: Mapping[str, str]) -> Settings:
    missing = [n for n in REQUIRED_W1 if not env.get(n, "").strip()]
    if missing:
        raise ConfigError("variabel wajib kosong: " + ", ".join(missing))
    app_env = env.get("APP_ENV") or "dev"
    if app_env not in ("dev", "prod"):
        raise ConfigError("APP_ENV harus dev atau prod")
    origin = env["APP_ORIGIN"].rstrip("/")
    if app_env == "prod" and not origin.startswith("https://"):
        raise ConfigError("APP_ORIGIN harus https:// di prod")
    return Settings(
        database_url=env["DATABASE_URL"],
        session_secret=env["SESSION_SECRET"],
        auth_password_hash=env["AUTH_PASSWORD_HASH"],
        app_origin=origin,
        session_ttl_days=_int(env, "SESSION_TTL_DAYS", 30),
        login_max_attempts=_int(env, "LOGIN_MAX_ATTEMPTS", 5),
        login_window_seconds=_int(env, "LOGIN_WINDOW_SECONDS", 900),
        display_tz=env.get("DISPLAY_TZ") or "Asia/Jakarta",
        app_env=app_env,
        trusted_proxy_headers=env.get("TRUSTED_PROXY_HEADERS", "") in ("1", "true", "yes"),
    )
