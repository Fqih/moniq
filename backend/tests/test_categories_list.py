import pytest
from sqlalchemy import text

from tests.test_capture_api import acct_id, counts


def count(db, sql):
    with db.migrator.connect() as c:
        return c.execute(text(sql)).scalar()


def test_create_category_makes_expense_account_atomically(authed, db):
    r = authed.post("/api/v1/categories", json={"name": "Makan"})
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Makan"
    with db.migrator.connect() as c:
        row = c.execute(text("select a.type, a.name from categories c join accounts a on a.id=c.expense_account_id where c.id=:i"),
                        {"i": body["id"]}).one()
    assert row[0] == "expense"


def test_duplicate_category_conflicts_and_leaves_no_trace(authed, db):
    assert authed.post("/api/v1/categories", json={"name": "Makan"}).status_code == 201
    before = (count(db, "select count(*) from accounts"), count(db, "select count(*) from categories"))
    for name in ("Makan", " makan ", "MAKAN"):
        r = authed.post("/api/v1/categories", json={"name": name})
        assert r.status_code == 409 and r.json()["error"]["code"] == "conflict"
    assert before == (count(db, "select count(*) from accounts"), count(db, "select count(*) from categories"))


@pytest.mark.parametrize("name", ["", "   ", 5, None, "x" * 61])
def test_category_name_validation(authed, name):
    assert authed.post("/api/v1/categories", json={"name": name}).status_code == 422


def test_capture_posts_to_new_category_expense_account(authed, db):
    cid = authed.post("/api/v1/categories", json={"name": "Transport"}).json()["id"]
    t = authed.post("/api/v1/transactions", json={"amount": 7000, "account_id": acct_id(db, "Tunai"), "category_id": cid}).json()
    with db.migrator.connect() as c:
        rows = c.execute(text("select a.type, p.amount from postings p join accounts a on a.id=p.account_id where txn_id=:t order by p.id"),
                         {"t": t["id"]}).all()
    assert rows == [("expense", 7000), ("asset", -7000)]


def test_list_transactions_filters(authed, db):
    dana, tunai = acct_id(db, "DANA"), acct_id(db, "Tunai")
    authed.post("/api/v1/transactions", json={"amount": 1000, "account_id": dana, "occurred_at": "2026-12-01T00:00:00+00:00"})
    authed.post("/api/v1/transactions", json={"amount": 2000, "account_id": dana, "occurred_at": "2026-12-10T00:00:00+00:00"})
    authed.post("/api/v1/transactions", json={"amount": 3000, "account_id": tunai, "occurred_at": "2026-12-20T00:00:00+00:00"})
    allr = authed.get("/api/v1/transactions").json()["transactions"]
    assert [t["amount"] for t in allr] == [3000, 2000, 1000]  # terbaru dulu
    assert [t["amount"] for t in authed.get(f"/api/v1/transactions?account_id={dana}").json()["transactions"]] == [2000, 1000]
    r = authed.get("/api/v1/transactions", params={"from": "2026-12-05T00:00:00+00:00", "to": "2026-12-15T00:00:00+00:00"})
    assert [t["amount"] for t in r.json()["transactions"]] == [2000]
    assert authed.get("/api/v1/transactions?status=confirmed").json()["transactions"].__len__() == 3
    assert authed.get("/api/v1/transactions?status=needs_review").json()["transactions"] == []


def test_list_transactions_rejects_bad_params(authed):
    assert authed.get("/api/v1/transactions?status=bogus").status_code == 422
    assert authed.get("/api/v1/transactions?account_id=abc").status_code == 422
    assert authed.get("/api/v1/transactions?from=2026-12-01").status_code == 422
