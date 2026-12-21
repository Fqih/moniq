from datetime import datetime, timezone

import pytest
from sqlalchemy import text

from app.services import reconciliation
from tests.test_capture_api import acct_id


def txn(authed, db, amount, at, acc="DANA"):
    return authed.post("/api/v1/transactions", json={"amount": amount, "account_id": acct_id(db, acc), "occurred_at": at}).json()


def snap(authed, db, acc, real, at):
    return authed.post(f"/api/v1/accounts/{acct_id(db, acc)}/snapshots", json={"real_amount": real, "checked_at": at}).json()


def recon(authed, db, acc="DANA"):
    return authed.get(f"/api/v1/accounts/{acct_id(db, acc)}/reconciliation")


def test_difference_is_real_minus_book_at_checked_at(authed, db):
    d = acct_id(db, "DANA")
    authed.post(f"/api/v1/accounts/{d}/opening-balance", json={"amount": 100000, "occurred_at": "2026-12-01T00:00:00+00:00"})
    txn(authed, db, 30000, "2026-12-05T00:00:00+00:00")
    txn(authed, db, 99999, "2026-12-20T00:00:00+00:00")  # sesudah checked_at: tidak dihitung
    s = snap(authed, db, "DANA", 65000, "2026-12-10T00:00:00+00:00")
    r = recon(authed, db).json()
    assert r["snapshot_id"] == s["id"] and r["real_amount"] == 65000
    assert r["book_balance"] == 70000 and r["difference"] == -5000


def test_reversal_corrects_book_balance_without_touching_snapshot(authed, db):
    """Tes #9."""
    d = acct_id(db, "DANA")
    authed.post(f"/api/v1/accounts/{d}/opening-balance", json={"amount": 100000, "occurred_at": "2026-12-01T00:00:00+00:00"})
    t = txn(authed, db, 30000, "2026-12-05T00:00:00+00:00")
    s = snap(authed, db, "DANA", 100000, "2026-12-10T00:00:00+00:00")
    assert recon(authed, db).json()["difference"] == 30000
    with db.migrator.connect() as c:
        row_before = c.execute(text("select * from balance_snapshots where id=:i"), {"i": s["id"]}).one()
    assert authed.post(f"/api/v1/transactions/{t['id']}/reverse").status_code == 201
    r = recon(authed, db).json()
    assert r["book_balance"] == 100000 and r["difference"] == 0
    with db.migrator.connect() as c:
        assert c.execute(text("select * from balance_snapshots where id=:i"), {"i": s["id"]}).one() == row_before


def test_spaylater_book_balance_sign(authed, db):
    """Tes #10 bagian tanda."""
    sp = acct_id(db, "SPayLater")
    authed.post(f"/api/v1/accounts/{sp}/opening-balance", json={"amount": 250000, "occurred_at": "2026-12-01T00:00:00+00:00"})
    snap(authed, db, "SPayLater", 300000, "2026-12-10T00:00:00+00:00")
    r = recon(authed, db, "SPayLater").json()
    assert r["book_balance"] == 250000 and r["difference"] == 50000


def test_account_without_postings_has_zero_book_balance(authed, db):
    snap(authed, db, "Tunai", 7000, "2026-12-10T00:00:00+00:00")
    r = recon(authed, db, "Tunai").json()
    assert r["book_balance"] == 0 and r["difference"] == 7000


def test_uses_latest_snapshot_and_errors(authed, db):
    snap(authed, db, "Tunai", 1, "2026-12-01T00:00:00+00:00")
    s2 = snap(authed, db, "Tunai", 2, "2026-12-09T00:00:00+00:00")
    assert recon(authed, db, "Tunai").json()["snapshot_id"] == s2["id"]
    assert recon(authed, db, "DANA").status_code == 404  # belum ada snapshot
    assert authed.get("/api/v1/accounts/99999/reconciliation").status_code == 404
    assert recon(authed, db, "adjustment").status_code == 422


def test_book_balance_ignores_recorded_at(db):
    """recorded_at tidak dipakai: posting yang dicatat belakangan tapi occurred_at lama tetap dihitung."""
    from app.services import ledger

    with db.app.begin() as c:
        ledger.opening_balance(c, account_id=acct_id(db, "DANA"), amount=500, occurred_at=datetime(2026, 1, 1, tzinfo=timezone.utc))
    with db.app.connect() as c:
        assert reconciliation.book_balance(c, acct_id(db, "DANA"), datetime(2026, 6, 1, tzinfo=timezone.utc)) == 500
        assert reconciliation.book_balance(c, acct_id(db, "DANA"), datetime(2025, 12, 31, tzinfo=timezone.utc)) == 0
