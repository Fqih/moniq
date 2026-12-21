from datetime import datetime, timezone

from fastapi import APIRouter
from sqlalchemy import text

from app import auth
from app.schemas import OpeningBalanceIn, SnapshotIn
from app.services import ledger, reconciliation

router = APIRouter()


@router.get("/accounts")
def list_accounts(conn: auth.Conn):
    rows = conn.execute(
        text(
            """SELECT a.id, a.name, a.type,
                      (CASE WHEN a.type = 'liability' THEN -COALESCE(SUM(p.amount), 0)
                            ELSE COALESCE(SUM(p.amount), 0) END)::bigint AS balance
               FROM accounts a
               LEFT JOIN postings p ON p.account_id = a.id
               LEFT JOIN transactions t ON t.id = p.txn_id AND t.status = 'confirmed'
               WHERE a.type IN ('asset', 'liability') GROUP BY a.id ORDER BY a.id"""
        )
    ).mappings().all()
    snaps = reconciliation.last_snapshots(conn)
    now = datetime.now(timezone.utc)
    accounts = []
    for r in rows:
        snap = snaps.get(r["id"])
        accounts.append({**r, "last_snapshot": snap,
                         "snapshot_stale": reconciliation.is_stale(snap["checked_at"] if snap else None, now)})
    return {
        "accounts": accounts,
        "cash_available": sum(a["balance"] for a in accounts if a["type"] == "asset"),
        "liabilities_total": sum(a["balance"] for a in accounts if a["type"] == "liability"),
    }


@router.post("/accounts/{account_id}/opening-balance", status_code=201)
def opening_balance(account_id: int, body: OpeningBalanceIn, conn: auth.Conn):
    return ledger.opening_balance(conn, account_id=account_id, **body.model_dump())


@router.post("/accounts/{account_id}/snapshots", status_code=201)
def create_snapshot(account_id: int, body: SnapshotIn, conn: auth.Conn):
    return reconciliation.create_snapshot(conn, account_id, body.real_amount, body.checked_at, body.note)
