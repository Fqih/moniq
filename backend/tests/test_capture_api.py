import pytest
from sqlalchemy import text


def acct_id(db, name):
    with db.migrator.connect() as c:
        return c.execute(text("select id from accounts where name=:n"), {"n": name}).scalar()


def counts(db):
    with db.migrator.connect() as c:
        return (c.execute(text("select count(*) from transactions")).scalar(),
                c.execute(text("select count(*) from postings")).scalar())


@pytest.mark.parametrize("amount", [None, "", "1000", 1000.5, 1000.0, 0, -1, True, [], {}])
def test_capture_rejects_bad_amount(authed, db, amount):
    r = authed.post("/api/v1/transactions", json={"amount": amount, "account_id": acct_id(db, "DANA")})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"
    assert "amount" in r.json()["error"]["fields"]
    assert counts(db) == (0, 0)


def test_capture_missing_fields(authed, db):
    r = authed.post("/api/v1/transactions", json={})
    assert r.status_code == 422
    assert set(r.json()["error"]["fields"]) == {"amount", "account_id"}


def test_capture_error_never_echoes_input_value(authed, db):
    r = authed.post("/api/v1/transactions", json={"amount": "98765abc", "account_id": 1})
    assert "98765abc" not in r.text


@pytest.mark.parametrize("name", ["SPayLater", "adjustment"])
def test_capture_rejects_non_asset_account(authed, db, name):
    r = authed.post("/api/v1/transactions", json={"amount": 1000, "account_id": acct_id(db, name)})
    assert r.status_code == 422 and "account_id" in r.json()["error"]["fields"]
    assert counts(db) == (0, 0)


def test_capture_rejects_unknown_category(authed, db):
    r = authed.post("/api/v1/transactions", json={"amount": 1000, "account_id": acct_id(db, "DANA"), "category_id": 9999})
    assert r.status_code == 422 and "category_id" in r.json()["error"]["fields"]
    assert counts(db) == (0, 0)


def test_capture_rejects_naive_occurred_at(authed, db):
    r = authed.post("/api/v1/transactions", json={"amount": 1000, "account_id": acct_id(db, "DANA"), "occurred_at": "2026-12-21T10:00:00"})
    assert r.status_code == 422 and "occurred_at" in r.json()["error"]["fields"]


def test_valid_capture_201_and_visible_in_accounts(authed, db):
    dana = acct_id(db, "DANA")
    r = authed.post("/api/v1/transactions", json={"amount": 18000, "account_id": dana, "merchant": "Kopi X"})
    assert r.status_code == 201
    body = r.json()
    assert body["amount"] == 18000 and body["status"] == "confirmed" and body["origin"] == "manual"
    assert r.headers["cache-control"] == "no-store"
    acc = authed.get("/api/v1/accounts").json()
    by_name = {a["name"]: a for a in acc["accounts"]}
    assert by_name["DANA"]["balance"] == -18000
    assert by_name["Tunai"]["balance"] == 0
    assert acc["cash_available"] == -18000
    assert {a["type"] for a in acc["accounts"]} == {"asset", "liability"}


def test_capture_with_explicit_time(authed, db):
    r = authed.post("/api/v1/transactions", json={"amount": 1000, "account_id": acct_id(db, "Tunai"),
                                                   "occurred_at": "2026-12-20T08:00:00+07:00"})
    assert r.status_code == 201
    assert r.json()["occurred_at"].startswith("2026-12-20T01:00:00")


def test_categories_list(authed):
    r = authed.get("/api/v1/categories")
    assert r.status_code == 200
    assert [c["name"] for c in r.json()["categories"]] == ["uncategorized"]


@pytest.mark.parametrize("method,path", [("post", "/api/v1/transactions"), ("get", "/api/v1/accounts"), ("get", "/api/v1/categories")])
def test_endpoints_require_session(api, method, path):
    r = getattr(api, method)(path, **({"json": {}} if method == "post" else {}))
    assert r.status_code == 401
