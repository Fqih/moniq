from datetime import datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.errors import ApiError
from app.services.ledger import _invalid

STALE_AFTER = timedelta(days=7)


def is_stale(checked_at: datetime | None, now: datetime) -> bool:
    """Basi bila belum ada snapshot atau lebih dari 7 hari (tepat 7 hari = tidak basi)."""
    return checked_at is None or now - checked_at > STALE_AFTER


def create_snapshot(conn: Connection, account_id: int, real_amount: int, checked_at: datetime | None, note: str | None) -> dict:
    row = conn.execute(text("SELECT type FROM accounts WHERE id = :a"), {"a": account_id}).first()
    if row is None:
        raise ApiError(404, "not_found", "akun tidak ada")
    if row[0] not in ("asset", "liability"):
        raise _invalid("account_id", "hanya akun asset atau liability")
    now = datetime.now(timezone.utc)
    if checked_at is not None and checked_at > now + timedelta(minutes=5):
        raise _invalid("checked_at", "tidak boleh di masa depan")
    return dict(
        conn.execute(
            text(
                """INSERT INTO balance_snapshots(account_id, real_amount, checked_at, note)
                   VALUES (:a, :r, COALESCE(:c, now()), :n)
                   RETURNING id, account_id, real_amount, checked_at, note"""
            ),
            {"a": account_id, "r": real_amount, "c": checked_at, "n": note},
        ).mappings().one()
    )


def last_snapshots(conn: Connection) -> dict[int, dict]:
    rows = conn.execute(
        text(
            """SELECT DISTINCT ON (account_id) id, account_id, real_amount, checked_at, note
               FROM balance_snapshots ORDER BY account_id, checked_at DESC, id DESC"""
        )
    ).mappings().all()
    return {r["account_id"]: dict(r) for r in rows}


def book_balance(conn: Connection, account_id: int, checked_at: datetime) -> int:
    """Saldo buku tampilan per checked_at. Hanya occurred_at; recorded_at tidak dipakai."""
    row = conn.execute(
        text(
            """SELECT (CASE WHEN a.type IN ('liability','equity') THEN -COALESCE(SUM(p.amount), 0)
                            ELSE COALESCE(SUM(p.amount), 0) END)::bigint
               FROM accounts a
               LEFT JOIN postings p ON p.account_id = a.id
               LEFT JOIN transactions t ON t.id = p.txn_id AND t.status = 'confirmed' AND t.occurred_at <= :c
               WHERE a.id = :a AND (p.id IS NULL OR t.id IS NOT NULL)
               GROUP BY a.type"""
        ),
        {"a": account_id, "c": checked_at},
    ).first()
    return int(row[0]) if row else 0


def reconciliation(conn: Connection, account_id: int) -> dict:
    acc = conn.execute(text("SELECT type FROM accounts WHERE id = :a"), {"a": account_id}).first()
    if acc is None:
        raise ApiError(404, "not_found", "akun tidak ada")
    if acc[0] not in ("asset", "liability"):
        raise _invalid("account_id", "hanya akun asset atau liability")
    snap = conn.execute(
        text(
            """SELECT id, real_amount, checked_at FROM balance_snapshots
               WHERE account_id = :a ORDER BY checked_at DESC, id DESC LIMIT 1"""
        ),
        {"a": account_id},
    ).mappings().first()
    if snap is None:
        raise ApiError(404, "not_found", "belum ada snapshot untuk akun ini")
    book = book_balance(conn, account_id, snap["checked_at"])
    return {"snapshot_id": snap["id"], "real_amount": snap["real_amount"], "checked_at": snap["checked_at"],
            "book_balance": book, "difference": snap["real_amount"] - book}


def adjust(conn: Connection, account_id: int, *, snapshot_id: int, reason: str, expected_diff: int) -> dict:
    """Penyesuaian eksplisit atas selisih snapshot. Tidak pernah otomatis (FR-5)."""
    from app.services import ledger

    acc = conn.execute(text("SELECT type FROM accounts WHERE id = :a"), {"a": account_id}).first()
    if acc is None:
        raise ApiError(404, "not_found", "akun tidak ada")
    if acc[0] not in ("asset", "liability"):
        raise _invalid("account_id", "hanya akun asset atau liability")
    adj_acc = conn.execute(text("SELECT id FROM accounts WHERE name = 'adjustment'")).scalar_one()
    ledger.lock_accounts(conn, [account_id])
    snap = conn.execute(
        text("SELECT real_amount, checked_at FROM balance_snapshots WHERE id = :s AND account_id = :a"),
        {"s": snapshot_id, "a": account_id},
    ).first()
    if snap is None:
        raise _invalid("snapshot_id", "bukan snapshot milik akun ini")
    diff = snap[0] - book_balance(conn, account_id, snap[1])  # dihitung ulang setelah kunci
    if diff == 0:
        raise ApiError(409, "no_difference", "tidak ada selisih")
    if diff != expected_diff:
        raise ApiError(409, "conflict", "selisih sudah berubah, muat ulang")
    txn = ledger._insert_txn(conn, kind="adjustment", amount=abs(diff), account_id=account_id,
                             origin="manual", occurred_at=snap[1], note=reason.strip())
    sign = 1 if acc[0] == "asset" else -1
    return ledger._post_and_finalize(conn, txn, [(account_id, sign * diff), (adj_acc, -sign * diff)])
