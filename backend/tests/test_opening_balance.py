import pytest
from sqlalchemy import text

from tests.test_capture_api import acct_id, counts


def postings(db, tid):
    with db.migrator.connect() as c:
        return c.execute(text("select a.name, p.amount from postings p join accounts a on a.id=p.account_id where txn_id=:t order by p.id"), {"t": tid}).all()


def test_asset_opening_balance_pattern_and_display(authed, db):
    r = authed.post(f"/api/v1/accounts/{acct_id(db, 'DANA')}/opening-balance", json={"amount": 500000})
    assert r.status_code == 201
    assert r.json()["kind"] == "opening_balance" and r.json()["origin"] == "manual"
    assert postings(db, r.json()["id"]) == [("DANA", 500000), ("opening_balance", -500000)]
    body = authed.get("/api/v1/accounts").json()
    by = {a["name"]: a for a in body["accounts"]}
    assert by["DANA"]["balance"] == 500000 and body["cash_available"] == 500000


def test_spaylater_opening_balance_is_positive_debt_not_cash(authed, db):
    r = authed.post(f"/api/v1/accounts/{acct_id(db, 'SPayLater')}/opening-balance", json={"amount": 300000})
    assert r.status_code == 201
    assert sorted(postings(db, r.json()["id"])) == [("SPayLater", -300000), ("opening_balance", 300000)]
    body = authed.get("/api/v1/accounts").json()
    by = {a["name"]: a for a in body["accounts"]}
    assert by["SPayLater"]["balance"] == 300000  # utang tampil positif
    assert body["liabilities_total"] == 300000
    assert body["cash_available"] == 0  # liabilitas tidak masuk kas


@pytest.mark.parametrize("name", ["opening_balance", "adjustment", "uncategorized"])
def test_opening_balance_rejects_equity_and_expense(authed, db, name):
    r = authed.post(f"/api/v1/accounts/{acct_id(db, name)}/opening-balance", json={"amount": 1000})
    assert r.status_code == 422 and counts(db) == (0, 0)


@pytest.mark.parametrize("amount", [0, -1, 1.5, "10", None])
def test_opening_balance_rejects_bad_amount(authed, db, amount):
    r = authed.post(f"/api/v1/accounts/{acct_id(db, 'DANA')}/opening-balance", json={"amount": amount})
    assert r.status_code == 422 and counts(db) == (0, 0)


def test_opening_balance_unknown_account_422(authed, db):
    assert authed.post("/api/v1/accounts/99999/opening-balance", json={"amount": 1000}).status_code == 422
