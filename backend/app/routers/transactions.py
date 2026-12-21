from typing import Annotated, Literal

from fastapi import APIRouter, Query
from pydantic import AwareDatetime
from sqlalchemy import text

from app import auth
from app.schemas import CaptureIn, LiabilityPaymentIn, TransferIn
from app.services import ledger

router = APIRouter()


@router.post("/transactions", status_code=201)
def capture(body: CaptureIn, conn: auth.Conn):
    return ledger.create_expense(conn, **body.model_dump())


@router.get("/transactions")
def list_transactions(
    conn: auth.Conn,
    account_id: int | None = None,
    status: Literal["needs_review", "confirmed", "rejected"] | None = None,
    date_from: Annotated[AwareDatetime | None, Query(alias="from")] = None,
    date_to: Annotated[AwareDatetime | None, Query(alias="to")] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
):
    rows = conn.execute(
        text(
            """SELECT id, occurred_at, kind, amount, account_id, counter_account_id, merchant_id,
                      category_id, status, origin, note, reverses_txn_id
               FROM transactions
               WHERE (CAST(:acc AS bigint) IS NULL OR account_id = :acc OR counter_account_id = :acc)
                 AND (CAST(:st AS text) IS NULL OR status = :st)
                 AND (CAST(:f AS timestamptz) IS NULL OR occurred_at >= :f)
                 AND (CAST(:t AS timestamptz) IS NULL OR occurred_at <= :t)
               ORDER BY occurred_at DESC, id DESC LIMIT :lim"""
        ),
        {"acc": account_id, "st": status, "f": date_from, "t": date_to, "lim": limit},
    ).mappings().all()
    return {"transactions": [dict(r) for r in rows]}


@router.post("/transfers", status_code=201)
def create_transfer(body: TransferIn, conn: auth.Conn):
    return ledger.transfer(conn, **body.model_dump())


@router.post("/liability-payments", status_code=201)
def create_liability_payment(body: LiabilityPaymentIn, conn: auth.Conn):
    return ledger.liability_payment(conn, **body.model_dump())


@router.post("/transactions/{txn_id}/reverse", status_code=201)
def reverse_transaction(txn_id: int, conn: auth.Conn):
    return ledger.reverse(conn, txn_id)
