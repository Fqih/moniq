import pytest
from sqlalchemy import text

from app.services import categorization
from tests.test_capture_api import acct_id


def mk_category(authed, name):
    return authed.post("/api/v1/categories", json={"name": name}).json()["id"]


def mk_merchant(authed, name, cat=None):
    r = authed.post("/api/v1/merchants", json={"name": name, "default_category_id": cat})
    assert r.status_code == 201, r.text
    return r.json()


def test_merchant_create_patch_and_conflicts(authed):
    cat = mk_category(authed, "Makan")
    m = mk_merchant(authed, "Kopi X")
    assert m["default_category_id"] is None
    r = authed.patch(f"/api/v1/merchants/{m['id']}", json={"default_category_id": cat})
    assert r.status_code == 200 and r.json()["default_category_id"] == cat
    assert authed.patch(f"/api/v1/merchants/{m['id']}", json={"default_category_id": None}).json()["default_category_id"] is None
    assert authed.post("/api/v1/merchants", json={"name": " kopi  x "}).status_code == 409
    assert authed.post("/api/v1/merchants", json={"name": "Z", "default_category_id": 9999}).status_code == 422
    assert authed.patch("/api/v1/merchants/9999", json={"default_category_id": None}).status_code == 404
    assert authed.patch(f"/api/v1/merchants/{m['id']}", json={"default_category_id": 9999}).status_code == 422


def test_alias_create_list_conflict(authed):
    m = mk_merchant(authed, "Kopi X")
    r = authed.post("/api/v1/merchant-aliases", json={"alias": "  KOPI X cab 2 ", "merchant_id": m["id"]})
    assert r.status_code == 201 and r.json() == {"alias_norm": "kopi x cab 2", "merchant_id": m["id"]}
    assert authed.post("/api/v1/merchant-aliases", json={"alias": "kopi x cab 2", "merchant_id": m["id"]}).status_code == 409
    assert authed.post("/api/v1/merchant-aliases", json={"alias": "x", "merchant_id": 9999}).status_code == 422
    assert authed.post("/api/v1/merchant-aliases", json={"alias": "   ", "merchant_id": m["id"]}).status_code == 422
    assert authed.get("/api/v1/merchant-aliases").json()["aliases"] == [{"alias_norm": "kopi x cab 2", "merchant_id": m["id"]}]


def test_by_alias_exact_match_only_deterministic(authed, db):
    cat = mk_category(authed, "Makan")
    m = mk_merchant(authed, "Kopi X", cat)
    authed.post("/api/v1/merchant-aliases", json={"alias": "kopi x cab 2", "merchant_id": m["id"]})
    with db.app.connect() as c:
        for label in ("KOPI X  Cab 2", "kopi x cab 2 ", "Kopi X Cab 2"):
            hit = categorization.by_alias(c, label)
            assert (hit.merchant_id, hit.default_category_id) == (m["id"], cat)
        # tanpa fuzzy: kemiripan, awalan, dan label kosong tidak cocok
        for label in ("kopi x cab 3", "kopi x", "kopi x cab", "", "   ", None):
            assert categorization.by_alias(c, label) is None


def test_alias_to_merchant_without_default_gives_no_category(authed, db):
    m = mk_merchant(authed, "Toko Y")
    authed.post("/api/v1/merchant-aliases", json={"alias": "toko y 1", "merchant_id": m["id"]})
    with db.app.connect() as c:
        hit = categorization.by_alias(c, "toko y 1")
    assert hit.merchant_id == m["id"] and hit.default_category_id is None


def test_endpoints_require_session(api):
    for method, path in (("get", "/api/v1/merchant-aliases"), ("post", "/api/v1/merchant-aliases"),
                         ("post", "/api/v1/merchants"), ("patch", "/api/v1/merchants/1")):
        assert getattr(api, method)(path, **({} if method == "get" else {"json": {}})).status_code == 401


# --- TK-305: kategori aturan pada capture ---------------------------------------------


def expense_account_of(db, txn_id):
    with db.migrator.connect() as c:
        return c.execute(text("""select a.name from postings p join accounts a on a.id=p.account_id
                                 where p.txn_id=:t and a.type='expense'"""), {"t": txn_id}).scalar()


def capture(authed, db, label=None, **kw):
    body = {"amount": 1000, "account_id": acct_id(db, "DANA"), "merchant": label, **kw}
    r = authed.post("/api/v1/transactions", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def setup_rule(authed):
    cat = mk_category(authed, "Makan")
    m = mk_merchant(authed, "Kopi X", cat)
    authed.post("/api/v1/merchant-aliases", json={"alias": "kopi x cab 2", "merchant_id": m["id"]})
    return cat, m


def test_aliased_merchant_posts_to_default_category_account(authed, db):
    cat, m = setup_rule(authed)
    t = capture(authed, db, "KOPI X Cab 2")
    assert t["category_id"] == cat and t["merchant_id"] == m["id"]
    assert expense_account_of(db, t["id"]) == "beban:Makan"


def test_explicit_category_wins(authed, db):
    setup_rule(authed)
    other = mk_category(authed, "Hiburan")
    t = capture(authed, db, "kopi x cab 2", category_id=other)
    assert t["category_id"] == other and expense_account_of(db, t["id"]) == "beban:Hiburan"


def test_unknown_or_no_merchant_is_uncategorized(authed, db):
    setup_rule(authed)
    for label in ("warung baru", "kopi x cab 3", None):
        t = capture(authed, db, label)
        assert expense_account_of(db, t["id"]) == "uncategorized", label


def test_merchant_without_default_is_uncategorized_but_linked(authed, db):
    m = mk_merchant(authed, "Toko Y")
    authed.post("/api/v1/merchant-aliases", json={"alias": "toko y 1", "merchant_id": m["id"]})
    t = capture(authed, db, "toko y 1")
    assert t["merchant_id"] == m["id"] and expense_account_of(db, t["id"]) == "uncategorized"


def test_same_input_same_result(authed, db):
    setup_rule(authed)
    assert {capture(authed, db, "kopi x cab 2")["category_id"] for _ in range(3)}.__len__() == 1
