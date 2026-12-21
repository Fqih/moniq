import threading

import pytest
from sqlalchemy import text

from app.errors import ApiError
from app.services import ledger, reconciliation
from tests.test_capture_api import acct_id, counts
from tests.test_opening_balance import postings
from tests.test_reconciliation import recon, snap

T0 = "2026-12-01T00:00:00+00:00"
T1 = "2026-12-10T00:00:00+00:00"


def adjust(authed, db, acc, snapshot_id, diff, reason="selisih biaya admin", confirm=True, **kw):
    body = {"snapshot_id": snapshot_id, "reason": reason, "confirm": confirm, "expected_diff": diff, **kw}
    return authed.post(f"/api/v1/accounts/{acct_id(db, acc)}/adjustments", json=body)


def setup_dana(authed, db, opening=100000, real=95000):
    authed.post(f"/api/v1/accounts/{acct_id(db, 'DANA')}/opening-balance", json={"amount": opening, "occurred_at": T0})
    return snap(authed, db, "DANA", real, T1)


def test_asset_adjustment_zeroes_difference_with_pattern(authed, db):
    s = setup_dana(authed, db)
    assert recon(authed, db).json()["difference"] == -5000
    r = adjust(authed, db, "DANA", s["id"], -5000)
    assert r.status_code == 201
    b = r.json()
    assert b["kind"] == "adjustment" and b["amount"] == 5000 and b["origin"] == "manual"
    assert b["occurred_at"].startswith("2026-12-10T00:00:00") and b["note"] == "selisih biaya admin"
    assert postings(db, b["id"]) == [("DANA", -5000), ("adjustment", 5000)]
    assert recon(authed, db).json()["difference"] == 0


def test_liability_debt_up_credits_spaylater(authed, db):
    """Tes #10: utang naik -> SPayLater dikredit."""
    sp = acct_id(db, "SPayLater")
    authed.post(f"/api/v1/accounts/{sp}/opening-balance", json={"amount": 200000, "occurred_at": T0})
    s = snap(authed, db, "SPayLater", 230000, T1)
    r = adjust(authed, db, "SPayLater", s["id"], 30000)
    assert r.status_code == 201
    assert sorted(postings(db, r.json()["id"])) == [("SPayLater", -30000), ("adjustment", 30000)]
    assert recon(authed, db, "SPayLater").json()["difference"] == 0


def test_debt_down_debits_spaylater(authed, db):
    sp = acct_id(db, "SPayLater")
    authed.post(f"/api/v1/accounts/{sp}/opening-balance", json={"amount": 200000, "occurred_at": T0})
    s = snap(authed, db, "SPayLater", 150000, T1)
    r = adjust(authed, db, "SPayLater", s["id"], -50000)
    assert sorted(postings(db, r.json()["id"])) == [("SPayLater", 50000), ("adjustment", -50000)]


@pytest.mark.parametrize("kw", [dict(confirm=False), dict(reason=""), dict(reason="   ")])
def test_without_confirmation_or_reason_no_postings(authed, db, kw):
    s = setup_dana(authed, db)
    before = counts(db)
    assert adjust(authed, db, "DANA", s["id"], -5000, **kw).status_code == 422
    assert counts(db) == before


def test_missing_fields_422(authed, db):
    setup_dana(authed, db)
    r = authed.post(f"/api/v1/accounts/{acct_id(db, 'DANA')}/adjustments", json={})
    assert r.status_code == 422


def test_snapshot_of_other_account_422(authed, db):
    setup_dana(authed, db)
    other = snap(authed, db, "Tunai", 10, T1)
    assert adjust(authed, db, "DANA", other["id"], -5000).status_code == 422
    assert adjust(authed, db, "DANA", 99999, -5000).status_code == 422


def test_repeat_gives_no_difference_and_stale_expected_conflicts(authed, db):
    s = setup_dana(authed, db)
    assert adjust(authed, db, "DANA", s["id"], 123).status_code == 409  # expected_diff tidak cocok
    assert adjust(authed, db, "DANA", s["id"], -5000).status_code == 201
    r = adjust(authed, db, "DANA", s["id"], -5000)
    assert r.status_code == 409 and r.json()["error"]["code"] == "no_difference"


def test_stale_expected_diff_after_reversal(authed, db):
    s = setup_dana(authed, db)
    t = authed.post("/api/v1/transactions", json={"amount": 1000, "account_id": acct_id(db, "DANA"), "occurred_at": "2026-12-05T00:00:00+00:00"}).json()
    diff = recon(authed, db).json()["difference"]
    authed.post(f"/api/v1/transactions/{t['id']}/reverse")
    r = adjust(authed, db, "DANA", s["id"], diff)
    assert r.status_code == 409 and r.json()["error"]["code"] == "conflict"


def test_equity_expense_rejected(authed, db):
    assert authed.post(f"/api/v1/accounts/{acct_id(db, 'adjustment')}/adjustments",
                       json={"snapshot_id": 1, "reason": "x", "confirm": True, "expected_diff": 1}).status_code == 422


def test_adjustment_concurrent_with_reversal_no_deadlock(db):
    with db.app.begin() as c:
        ledger.opening_balance(c, account_id=acct_id(db, "DANA"), amount=10000)
        t = ledger.create_expense(c, amount=1000, account_id=acct_id(db, "DANA"))
        sid = reconciliation.create_snapshot(c, acct_id(db, "DANA"), 5000, None, None)["id"]
    out = []

    def rev():
        with db.app.begin() as c:
            ledger.reverse(c, t["id"])
        out.append("rev")

    def adj():
        try:
            with db.app.begin() as c:
                reconciliation.adjust(c, acct_id(db, "DANA"), snapshot_id=sid, reason="x", expected_diff=-4000)
            out.append("adj")
        except ApiError as e:
            out.append(e.code)

    ts = [threading.Thread(target=rev), threading.Thread(target=adj)]
    [x.start() for x in ts]
    [x.join() for x in ts]
    assert "rev" in out and len(out) == 2 and set(out) <= {"rev", "adj", "conflict", "no_difference"}
