import hashlib
import hmac
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.config import Settings
from app.errors import ApiError

COOKIE = "moniq_session"
_hasher = PasswordHasher()


def _sig(secret: str, token: str) -> str:
    return hmac.new(secret.encode(), token.encode(), hashlib.sha256).hexdigest()


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def create_session(conn: Connection, settings: Settings) -> str:
    """Buat baris sesi (hanya hash token disimpan); kembalikan nilai cookie `token.tanda_tangan`."""
    conn.execute(text("DELETE FROM sessions WHERE expires_at <= now()"))
    token = secrets.token_urlsafe(32)
    conn.execute(
        text("INSERT INTO sessions(token_hash, expires_at) VALUES (:h, now() + make_interval(days => :d))"),
        {"h": _token_hash(token), "d": settings.session_ttl_days},
    )
    return f"{token}.{_sig(settings.session_secret, token)}"


def _parse(settings: Settings, cookie: str | None) -> str | None:
    if not cookie or "." not in cookie:
        return None
    token, sig = cookie.rsplit(".", 1)
    return token if hmac.compare_digest(sig, _sig(settings.session_secret, token)) else None


def get_conn(request: Request):
    """Satu koneksi = satu DB transaction per request (commit bila sukses)."""
    with request.app.state.engine.begin() as conn:
        yield conn


# scope="function": commit (dan error trigger saat commit) terjadi SEBELUM respons dikirim
Conn = Annotated[Connection, Depends(get_conn, scope="function")]


def client_ip(request: Request, settings: Settings) -> str:
    """IP klien. Header CF-Connecting-IP dipercaya hanya bila TRUSTED_PROXY_HEADERS (origin tak terbuka langsung)."""
    if settings.trusted_proxy_headers:
        ip = request.headers.get("cf-connecting-ip", "").strip()
        if ip:
            return ip
    return request.client.host if request.client else "unknown"


def current_token(request: Request) -> str | None:
    return _parse(request.app.state.settings, request.cookies.get(COOKIE))


def require_session(request: Request, conn: Conn) -> str:
    token = current_token(request)
    if token:
        row = conn.execute(
            text("SELECT 1 FROM sessions WHERE token_hash = :h AND expires_at > now()"),
            {"h": _token_hash(token)},
        ).first()
        if row:
            return token
    raise ApiError(401, "unauthenticated", "perlu login")


def revoke(conn: Connection, token: str) -> None:
    conn.execute(text("DELETE FROM sessions WHERE token_hash = :h"), {"h": _token_hash(token)})
