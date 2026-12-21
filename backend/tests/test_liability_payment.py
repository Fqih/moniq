import threading

import pytest
from sqlalchemy import text

from tests.test_capture_api import acct_id, counts
from tests.test_opening_balance import postings


def setup_debt(authed, db, cash=1_000_000, debt=300_000):
    authed.post(f"/api/v1/accounts/{acct_id(db, 'DANA')}/opening-balance", json={"amount": cash})
    authed.post(f"/api/v1/accounts/{acct_id(db, 'SPayLater')}/opening-balance", json={"amount": debt})


def balances(authed):
    b = authed.get("/api/v1/accounts").json()
    return {a["name"]: a["balance"] for a in b["accounts"]}, b


def pay(authed, db, amount, src="DANA"):
    return authed.post("/api/v1/liability-payments", json={"from_account_id": acct_id(db, src), "amount": amount})


def test_payment_lowers_cash_and_debt_without_expense(authed, db):
    setup_debt(authed, db)
    r = pay(authed, db, 100_000)
    assert r.status_code == 201 and r.json()["kind"] == "liability_payment"
    assert r.json()["counter_account_id"] == acct_id(db, "SPayLater")
    assert postings(db, r.json()["id"]) == [("SPayLater", 100_000), ("DANA", -100_000)]
    by, body = balances(authed)
    assert by["DANA"] == 900_000 and by["SPayLater"] == 200_000
    assert body["cash_available"] == 900_000 and body["liabilities_total"] == 200_000
    with db.migrator.connect() as c:
        assert c.execute(text("select count(*) from postings p join accounts a on a.id=p.account_id where a.type='expense'")).scalar() == 0


def test_payment_equal_to_debt_zeroes_it_then_more_conflicts(authed, db):
    setup_debt(authed, db)
    assert pay(authed, db, 300_000).status_code == 201
    assert balances(authed)[0]["SPayLater"] == 0
    before = counts(db)
    r = pay(authed, db, 1)
    assert r.status_code == 409 and r.json()["error"]["code"] == "conflict"
    assert "melebihi utang tercatat" in r.json()["error"]["message"]
    assert counts(db) == before


def test_payment_above_debt_conflicts_no_trace(authed, db):
    setup_debt(authed, db)
    before = counts(db)
    assert pay(authed, db, 300_001).status_code == 409
    assert counts(db) == before


@pytest.mark.parametrize("bad", [dict(src="SPayLater", amount=1000), dict(src="DANA", amount=0), dict(src="DANA", amount=1.5), dict(src="adjustment", amount=5)])
def test_payment_validation_422(authed, db, bad):
    setup_debt(authed, db)
    r = authed.post("/api/v1/liability-payments", json={"from_account_id": acct_id(db, bad["src"]), "amount": bad["amount"]})
    assert r.status_code == 422


def test_concurrent_payments_over_debt_second_rejected_never_negative(db):
    from app.errors import ApiError
    from app.services import ledger

    with db.app.begin() as c:
        ledger.opening_balance(c, account_id=acct_id(db, "DANA"), amount=1_000_000)
        ledger.opening_balance(c, account_id=acct_id(db, "SPayLater"), amount=100)
    results = []

    def run():
        try:
            with db.app.begin() as c:
                ledger.liability_payment(c, from_account_id=acct_id(db, "DANA"), amount=80)
            results.append("ok")
        except ApiError as e:
            results.append(e.status)

    ts = [threading.Thread(target=run) for _ in range(2)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(map(str, results)) == ["409", "ok"]
    with db.app.connect() as c:
        assert ledger.account_balance(c, acct_id(db, "SPayLater")) == 20


def test_concurrent_payments_within_debt_both_succeed(db):
    from app.services import ledger

    with db.app.begin() as c:
        ledger.opening_balance(c, account_id=acct_id(db, "DANA"), amount=1_000_000)
        ledger.opening_balance(c, account_id=acct_id(db, "SPayLater"), amount=100)
    def run():
        with db.app.begin() as c:
            ledger.liability_payment(c, from_account_id=acct_id(db, "DANA"), amount=50)
    ts = [threading.Thread(target=run) for _ in range(2)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    with db.app.connect() as c:
        assert ledger.account_balance(c, acct_id(db, "SPayLater")) == 0
