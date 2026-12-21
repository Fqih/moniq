import threading

import pytest
from sqlalchemy import text

from app.errors import ApiError
from app.services import ledger
from tests.test_capture_api import acct_id
from tests.test_opening_balance import postings


def mk(authed, db, amount=18000, acc="DANA"):
    return authed.post("/api/v1/transactions", json={"amount": amount, "account_id": acct_id(db, acc),
                                                      "occurred_at": "2026-12-01T05:00:00+00:00"}).json()


def test_reversal_restores_balance_and_keeps_old_postings(authed, db):
    t = mk(authed, db)
    before = postings(db, t["id"])
    r = authed.post(f"/api/v1/transactions/{t['id']}/reverse")
    assert r.status_code == 201
    body = r.json()
    assert body["kind"] == "reversal" and body["reverses_txn_id"] == t["id"] and body["origin"] == "manual"
    assert body["occurred_at"] == t["occurred_at"] and body["finalized_at"] is not None
    assert postings(db, t["id"]) == before  # posting lama tak tersentuh
    assert postings(db, body["id"]) == [("uncategorized", -18000), ("DANA", 18000)]
    by = {a["name"]: a["balance"] for a in authed.get("/api/v1/accounts").json()["accounts"]}
    assert by["DANA"] == 0


def test_reverse_transfer_and_payment_and_opening(authed, db):
    d, tn = acct_id(db, "DANA"), acct_id(db, "Tunai")
    ob = authed.post(f"/api/v1/accounts/{d}/opening-balance", json={"amount": 1000}).json()
    tf = authed.post("/api/v1/transfers", json={"from_account_id": d, "to_account_id": tn, "amount": 400}).json()
    for t in (tf, ob):
        assert authed.post(f"/api/v1/transactions/{t['id']}/reverse").status_code == 201
    by = {a["name"]: a["balance"] for a in authed.get("/api/v1/accounts").json()["accounts"]}
    assert by["DANA"] == 0 and by["Tunai"] == 0


def test_double_and_reversal_of_reversal_and_unknown(authed, db):
    t = mk(authed, db)
    r = authed.post(f"/api/v1/transactions/{t['id']}/reverse").json()
    assert authed.post(f"/api/v1/transactions/{t['id']}/reverse").status_code == 409
    resp = authed.post(f"/api/v1/transactions/{r['id']}/reverse")
    assert resp.status_code == 409 and resp.json()["error"]["code"] == "conflict"
    assert authed.post("/api/v1/transactions/99999/reverse").status_code == 404


def test_reverse_needs_review_conflicts(authed, db):
    with db.migrator.begin() as c:
        tid = c.execute(text("""insert into transactions(occurred_at, kind, amount, account_id, status, origin)
                                values (now(),'expense',5,1,'needs_review','import') returning id""")).scalar()
    assert authed.post(f"/api/v1/transactions/{tid}/reverse").status_code == 409


def test_concurrent_reversals_exactly_one_wins(db):
    with db.app.begin() as c:
        t = ledger.create_expense(c, amount=500, account_id=acct_id(db, "DANA"))
    out = []

    def run():
        try:
            with db.app.begin() as c:
                ledger.reverse(c, t["id"])
            out.append("ok")
        except ApiError as e:
            out.append(e.status)

    ts = [threading.Thread(target=run) for _ in range(4)]
    [x.start() for x in ts]
    [x.join() for x in ts]
    assert sorted(map(str, out)) == ["409", "409", "409", "ok"]
    with db.app.connect() as c:
        assert ledger.account_balance(c, acct_id(db, "DANA")) == 0
