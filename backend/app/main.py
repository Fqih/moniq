import logging
import os
import time

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.engine import Engine

from app import auth, errors
from app.config import Settings, load_settings
from app.db import make_engine
from app.ratelimit import LoginLimiter
from app.routers import accounts, categories, merchants, reconciliation, transactions
from app.routers import auth as auth_router


def create_app(settings: Settings | None = None, engine: Engine | None = None) -> FastAPI:
    settings = settings or load_settings(os.environ)
    app = FastAPI(title="Moniq", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings = settings
    app.state.engine = engine or make_engine(settings.database_url)
    app.state.login_limiter = LoginLimiter(settings.login_max_attempts, settings.login_window_seconds)
    errors.install(app)

    log = logging.getLogger("moniq.access")

    @app.middleware("http")
    async def guard(request: Request, call_next):
        start = time.monotonic()
        if request.method not in ("GET", "HEAD") and request.headers.get("origin") != settings.app_origin:
            response = JSONResponse(errors.body("forbidden_origin", "origin tidak diizinkan"), status_code=403)
        else:
            response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        # hanya metadata: metode, path (tanpa query), status, durasi. Tanpa body/nominal.
        log.info("%s %s %s %dms", request.method, request.url.path, response.status_code,
                 (time.monotonic() - start) * 1000)
        return response

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    api = APIRouter(prefix="/api/v1")
    api.include_router(auth_router.public)
    # semua router data lain didaftarkan di sini dan wajib sesi
    guarded = APIRouter(dependencies=[Depends(auth.require_session)])
    guarded.include_router(auth_router.protected)
    for r in (accounts.router, categories.router, transactions.router, reconciliation.router, merchants.router):
        guarded.include_router(r)
    api.include_router(guarded)
    app.include_router(api)
    return app


def app_factory() -> FastAPI:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    return create_app()
