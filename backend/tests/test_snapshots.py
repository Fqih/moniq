from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.services.reconciliation import is_stale
from tests.test_capture_api import acct_id

NOW = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)


def test_is_stale_boundaries():
    assert is_stale(None, NOW) is True
    assert is_stale(NOW - timedelta(days=7, seconds=1), NOW) is True
    assert is_stale(NOW - timedelta(days=7), NOW) is False  # tepat 7 hari
    assert is_stale(NOW - timedelta(days=6), NOW) is False


def snap(authed, db, name, amount, checked=None, **kw):
    body = {"real_amount": amount, **({"checked_at": checked} if checked else {}), **kw}
    return authed.post(f"/api/v1/accounts/{acct_id(db, name)}/snapshots", json=body)


def test_snapshot_saved_with_amount_and_time(authed, db):
    r = snap(authed, db, "DANA", 123456, "2026-12-20T10:00:00+07:00", note="cek aplikasi")
    assert r.status_code == 201
    assert r.json()["real_amount"] == 123456 and r.json()["checked_at"].startswith("2026-12-20T03:00:00")


def test_snapshot_table_has_no_book_balance_column(db):
    with db.migrator.connect() as c:
        cols = {r[0] for r in c.execute(text("select column_name from information_schema.columns where table_name='balance_snapshots'"))}
    assert cols == {"id", "account_id", "real_amount", "checked_at", "note", "created_at"}


@pytest.mark.parametrize("name", ["opening_balance", "adjustment", "uncategorized"])
def test_snapshot_rejects_equity_expense(authed, db, name):
    assert snap(authed, db, name, 100).status_code == 422


def test_snapshot_unknown_account_404_and_bad_amount_422(authed, db):
    assert authed.post("/api/v1/accounts/99999/snapshots", json={"real_amount": 5}).status_code == 404
    assert snap(authed, db, "DANA", 1.5).status_code == 422
    assert snap(authed, db, "DANA", "5").status_code == 422


def test_snapshot_future_checked_at_rejected(authed, db):
    future = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    assert snap(authed, db, "DANA", 5, future).status_code == 422


def test_liability_snapshot_uses_display_convention(authed, db):
    r = snap(authed, db, "SPayLater", 250000)
    assert r.status_code == 201 and r.json()["real_amount"] == 250000


def test_accounts_report_latest_snapshot_and_stale_flag(authed, db):
    now = datetime.now(timezone.utc)
    snap(authed, db, "DANA", 100, (now - timedelta(days=8)).isoformat())
    snap(authed, db, "Tunai", 50, (now - timedelta(days=1)).isoformat())
    snap(authed, db, "Tunai", 70, (now - timedelta(days=2)).isoformat())  # lebih lama; bukan yang terakhir
    by = {a["name"]: a for a in authed.get("/api/v1/accounts").json()["accounts"]}
    assert by["DANA"]["snapshot_stale"] is True and by["DANA"]["last_snapshot"]["real_amount"] == 100
    assert by["Tunai"]["snapshot_stale"] is False and by["Tunai"]["last_snapshot"]["real_amount"] == 50
    assert by["Livin' by Mandiri"]["last_snapshot"] is None and by["Livin' by Mandiri"]["snapshot_stale"] is True


@pytest.mark.parametrize("sql", ["update balance_snapshots set real_amount=1", "delete from balance_snapshots", "truncate balance_snapshots"])
def test_app_role_cannot_modify_snapshots(authed, db, sql):
    snap(authed, db, "DANA", 100)
    with pytest.raises(DBAPIError) as e:
        with db.app.begin() as c:
            c.execute(text(sql))
    assert e.value.orig.sqlstate == "42501"
