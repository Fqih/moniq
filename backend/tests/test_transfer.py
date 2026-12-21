import threading

import pytest
from sqlalchemy import text

from tests.test_capture_api import acct_id, counts
from tests.test_opening_balance import postings


def test_transfer_two_opposite_postings_no_expense(authed, db):
    d, t = acct_id(db, "DANA"), acct_id(db, "Tunai")
    authed.post(f"/api/v1/accounts/{d}/opening-balance", json={"amount": 100000})
    cash_before = authed.get("/api/v1/accounts").json()["cash_available"]
    r = authed.post("/api/v1/transfers", json={"from_account_id": d, "to_account_id": t, "amount": 40000})
    assert r.status_code == 201 and r.json()["kind"] == "transfer"
    assert r.json()["counter_account_id"] == t and r.json()["account_id"] == d
    assert postings(db, r.json()["id"]) == [("Tunai", 40000), ("DANA", -40000)]
    body = authed.get("/api/v1/accounts").json()
    by = {a["name"]: a["balance"] for a in body["accounts"]}
    assert by["DANA"] == 60000 and by["Tunai"] == 40000
    assert body["cash_available"] == cash_before  # kas tersedia tidak berubah
    with db.migrator.connect() as c:
        assert c.execute(text("select count(*) from postings p join accounts a on a.id=p.account_id where a.type='expense'")).scalar() == 0


def test_transfer_rejections(authed, db):
    d, t, s = acct_id(db, "DANA"), acct_id(db, "Tunai"), acct_id(db, "SPayLater")
    for body in (
        {"from_account_id": d, "to_account_id": d, "amount": 1000},  # sama (AT-6)
        {"from_account_id": d, "to_account_id": s, "amount": 1000},  # liability
        {"from_account_id": s, "to_account_id": t, "amount": 1000},
        {"from_account_id": d, "to_account_id": 99999, "amount": 1000},
        {"from_account_id": d, "to_account_id": t, "amount": 0},
        {"from_account_id": d, "to_account_id": t, "amount": 1.5},
        {"from_account_id": d, "to_account_id": t},
    ):
        r = authed.post("/api/v1/transfers", json=body)
        assert r.status_code == 422, body
    assert counts(db) == (0, 0)


def test_opposite_concurrent_transfers_do_not_deadlock(db):
    from app.services import ledger

    d, t = acct_id(db, "DANA"), acct_id(db, "Tunai")
    errs = []

    def run(a, b):
        try:
            for _ in range(10):
                with db.app.begin() as c:
                    ledger.transfer(c, from_account_id=a, to_account_id=b, amount=100)
        except Exception as e:  # pragma: no cover
            errs.append(e)

    ts = [threading.Thread(target=run, args=(d, t)), threading.Thread(target=run, args=(t, d))]
    [x.start() for x in ts]
    [x.join() for x in ts]
    assert errs == []
    with db.app.connect() as c:
        assert ledger.account_balance(c, d) == 0 and ledger.account_balance(c, t) == 0
