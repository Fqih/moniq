from fastapi import APIRouter, Depends
from sqlalchemy import text

from app import auth
from app.schemas import CategoryIn
from app.services import ledger

router = APIRouter()


@router.get("/categories")
def list_categories(conn: auth.Conn):
    rows = conn.execute(text("SELECT id, name FROM categories ORDER BY id")).mappings().all()
    return {"categories": [dict(r) for r in rows]}


@router.post("/categories", status_code=201)
def create_category(body: CategoryIn, conn: auth.Conn):
    return ledger.create_category(conn, body.name)
