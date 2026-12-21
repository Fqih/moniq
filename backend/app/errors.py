from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError
from starlette.exceptions import HTTPException as StarletteHTTPException


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, fields: dict[str, str] | None = None):
        self.status, self.code, self.message, self.fields = status, code, message, fields


def body(code: str, message: str, fields: dict[str, str] | None = None) -> dict:
    err: dict = {"code": code, "message": message}
    if fields:
        err["fields"] = fields
    return {"error": err}


def _fields(exc: RequestValidationError) -> dict[str, str]:
    # hanya nama field dan jenis kesalahan; tidak pernah mengembalikan nilai input
    out: dict[str, str] = {}
    for e in exc.errors():
        loc = [str(p) for p in e["loc"] if p not in ("body", "query", "path")]
        out[".".join(loc) or "body"] = e["msg"]
    return out


def install(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api(_: Request, exc: ApiError):
        return JSONResponse(body(exc.code, exc.message, exc.fields), status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        return JSONResponse(body("validation_error", "input tidak valid", _fields(exc)), status_code=422)

    @app.exception_handler(DBAPIError)
    async def _db(_: Request, exc: DBAPIError):
        # kode MQ001/MQ003 dari trigger ledger; pesan DB tidak diteruskan (bisa memuat nilai)
        if getattr(exc.orig, "sqlstate", None) in ("MQ001", "MQ003", "MQ004"):
            return JSONResponse(body("unbalanced_transaction", "transaksi ditolak: komposisi ledger tidak sah"), status_code=409)
        raise exc

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException):
        code = {404: "not_found", 401: "unauthenticated", 403: "forbidden"}.get(exc.status_code, "error")
        return JSONResponse(body(code, str(exc.detail)), status_code=exc.status_code)
