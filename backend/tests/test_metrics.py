from pathlib import Path

import pytest
from sqlalchemy import text

SQL = (Path(__file__).resolve().parents[1] / "ops" / "metrics" / "usage-days.sql")


def days_active(db):
    with db.migrator.connect() as c:
        return c.execute(text(SQL.read_text())).scalar()


def add(db, kind="expense", origin="manual", days_ago=0, hour_utc=5, status="needs_review"):
    """Sisipkan baris dengan created_at eksplisit (tanggal Jakarta = hari ini - days_ago, jam UTC tertentu)."""
    with db.migrator.begin() as c:
        c.execute(text(
            """insert into transactions(occurred_at, kind, amount, account_id, counter_account_id, status, origin, created_at)
               values (now(), :k, 100, 1, case when :k in ('transfer','liability_payment') then 2 end, :s, :o,
                       (((now() at time zone 'Asia/Jakarta')::date - :d) + make_interval(hours => :h)) at time zone 'UTC')"""),
            {"k": kind, "s": status, "o": origin, "d": days_ago, "h": hour_utc})


@pytest.fixture(autouse=True)
def _skip_without_ops():
    if not SQL.exists():
        pytest.skip("ops/ tidak ter-mount")


def test_manual_expense_counts_per_distinct_day(db):
    add(db, days_ago=0); add(db, days_ago=0); add(db, days_ago=1); add(db, days_ago=6)
    assert days_active(db) == 3


def test_other_kinds_and_import_not_counted(db):
    for kind in ("transfer", "opening_balance", "adjustment", "liability_payment"):
        add(db, kind=kind, days_ago=0)
    add(db, origin="import", days_ago=1)
    assert days_active(db) == 0


def test_window_is_seven_jakarta_days(db):
    add(db, days_ago=6); add(db, days_ago=7)
    assert days_active(db) == 1


def test_jakarta_date_boundary(db):
    # 20:00 UTC tanggal D = 03:00 tanggal D+1 di Jakarta: jatuh di hari yang sama dengan 02:00 UTC D+1
    add(db, days_ago=1, hour_utc=20); add(db, days_ago=0, hour_utc=2)
    assert days_active(db) == 1
    add(db, days_ago=1, hour_utc=5)  # hari Jakarta berbeda
    assert days_active(db) == 2


def test_real_capture_counts_once_per_day(authed, db):
    for _ in range(2):
        authed.post("/api/v1/transactions", json={"amount": 1000, "account_id": 2})
    authed.post("/api/v1/transfers", json={"from_account_id": 2, "to_account_id": 3, "amount": 10})
    assert days_active(db) == 1
