from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app import auth
from app.errors import ApiError
from app.schemas import AliasIn, MerchantIn, MerchantPatch
from app.services.ledger import _invalid
from app.services.merchants import normalize_merchant

router = APIRouter()  # API-only (pertanyaan terbuka 12)


def _check_category(conn: Connection, category_id: int | None) -> None:
    if category_id is not None and not conn.execute(text("SELECT 1 FROM categories WHERE id = :c"), {"c": category_id}).first():
        raise _invalid("default_category_id", "kategori tidak ada")


@router.post("/merchants", status_code=201)
def create_merchant(body: MerchantIn, conn: auth.Conn):
    norm = normalize_merchant(body.name)
    if not norm:
        raise _invalid("name", "tidak boleh kosong")
    _check_category(conn, body.default_category_id)
    row = conn.execute(
        text(
            """INSERT INTO merchants(name, name_norm, default_category_id) VALUES (:n, :nn, :c)
               ON CONFLICT (name_norm) DO NOTHING RETURNING id, name, name_norm, default_category_id"""
        ),
        {"n": body.name.strip(), "nn": norm, "c": body.default_category_id},
    ).mappings().first()
    if row is None:
        raise ApiError(409, "conflict", "merchant sudah ada")
    return dict(row)


@router.patch("/merchants/{merchant_id}")
def patch_merchant(merchant_id: int, body: MerchantPatch, conn: auth.Conn):
    _check_category(conn, body.default_category_id)
    row = conn.execute(
        text(
            """UPDATE merchants SET default_category_id = :c WHERE id = :i
               RETURNING id, name, name_norm, default_category_id"""
        ),
        {"c": body.default_category_id, "i": merchant_id},
    ).mappings().first()
    if row is None:
        raise ApiError(404, "not_found", "merchant tidak ada")
    return dict(row)


@router.get("/merchant-aliases")
def list_aliases(conn: auth.Conn):
    rows = conn.execute(text("SELECT alias_norm, merchant_id FROM merchant_alias ORDER BY alias_norm")).mappings().all()
    return {"aliases": [dict(r) for r in rows]}


@router.post("/merchant-aliases", status_code=201)
def create_alias(body: AliasIn, conn: auth.Conn):
    norm = normalize_merchant(body.alias)
    if not norm:
        raise _invalid("alias", "tidak boleh kosong")
    if not conn.execute(text("SELECT 1 FROM merchants WHERE id = :m"), {"m": body.merchant_id}).first():
        raise _invalid("merchant_id", "merchant tidak ada")
    row = conn.execute(
        text(
            """INSERT INTO merchant_alias(alias_norm, merchant_id) VALUES (:a, :m)
               ON CONFLICT (alias_norm) DO NOTHING RETURNING alias_norm, merchant_id"""
        ),
        {"a": norm, "m": body.merchant_id},
    ).mappings().first()
    if row is None:
        raise ApiError(409, "conflict", "alias sudah ada")
    return dict(row)
