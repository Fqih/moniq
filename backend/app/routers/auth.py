from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, StrictStr

from app import auth
from app.errors import ApiError

public = APIRouter(prefix="/auth")
protected = APIRouter(prefix="/auth")


class Login(BaseModel):
    password: StrictStr


@public.post("/login")
def login(body: Login, request: Request, response: Response, conn: auth.Conn):
    settings = request.app.state.settings
    limiter = request.app.state.login_limiter
    ip = auth.client_ip(request, settings)
    if limiter.blocked(ip):
        raise ApiError(429, "rate_limited", "terlalu banyak percobaan, coba lagi nanti")
    if not auth.verify_password(settings.auth_password_hash, body.password):
        limiter.fail(ip)
        raise ApiError(401, "unauthenticated", "kredensial salah")
    limiter.clear(ip)
    cookie = auth.create_session(conn, settings)
    response.set_cookie(
        auth.COOKIE, cookie, max_age=settings.session_ttl_days * 86400,
        httponly=True, secure=True, samesite="strict", path="/",
    )
    return {"authenticated": True}


@protected.post("/logout")
def logout(response: Response, conn: auth.Conn, token: str = Depends(auth.require_session)):
    auth.revoke(conn, token)
    response.delete_cookie(auth.COOKIE, path="/", httponly=True, secure=True, samesite="strict")
    return {"authenticated": False}
