"""Invarian ledger pada PostgreSQL asli (NFR-2). Tiap tes memakai DB hasil kloning template."""
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError


def q(engine, sql, **p):
    with engine.connect() as c:
        return c.execute(text(sql), p).all()


# --- TK-004: skema inti dan seed ---------------------------------------------


def test_seed_has_exactly_seven_accounts(db):
    rows = dict(q(db.migrator, "select name, type from accounts"))
    assert rows == {
        "Livin' by Mandiri": "asset",
        "DANA": "asset",
        "Tunai": "asset",
        "SPayLater": "liability",
        "opening_balance": "equity",
        "adjustment": "equity",
        "uncategorized": "expense",
    }


def test_uncategorized_category_points_to_expense_account(db):
    rows = q(
        db.migrator,
        "select c.name, a.name, a.type from categories c join accounts a on a.id=c.expense_account_id",
    )
    assert rows == [("uncategorized", "uncategorized", "expense")]


def test_money_is_bigint_and_time_is_timestamptz(db):
    cols = dict(
        ((t, c), d)
        for t, c, d in q(
            db.migrator,
            """select table_name, column_name, data_type from information_schema.columns
               where table_schema='public'""",
        )
    )
    assert cols[("transactions", "amount")] == "bigint"
    assert cols[("postings", "amount")] == "bigint"
    for key in [("transactions", "occurred_at"), ("transactions", "finalized_at"),
                ("transactions", "created_at"), ("postings", "recorded_at")]:
        assert cols[key] == "timestamp with time zone", key


def _insert_txn(engine, **over):
    base = dict(kind="expense", amount=1000, account_id=1, status="needs_review", origin="manual")
    base.update(over)
    with engine.begin() as c:
        c.execute(
            text(
                """insert into transactions(occurred_at, kind, amount, account_id, status, origin)
                   values (now(), :kind, :amount, (select id from accounts where name='DANA'), :status, :origin)"""
            ),
            base,
        )


def test_valid_needs_review_insert_ok(db):
    _insert_txn(db.migrator)
    assert q(db.migrator, "select count(*) from transactions") == [(1,)]


@pytest.mark.parametrize("origin", ["csv", "", "MANUAL"])
def test_origin_rejects_values_outside_manual_import(db, origin):
    with pytest.raises(DBAPIError, match="transactions_origin_check"):
        _insert_txn(db.migrator, origin=origin)


@pytest.mark.parametrize("amount", [0, -1, -1000])
def test_transaction_amount_must_be_positive(db, amount):
    with pytest.raises(DBAPIError, match="transactions_amount_positive"):
        _insert_txn(db.migrator, amount=amount)


def test_posting_amount_must_be_nonzero(db):
    with pytest.raises(DBAPIError, match="postings_amount_nonzero"):
        with db.migrator.begin() as c:
            t = c.execute(text("""insert into transactions(occurred_at, kind, amount, account_id, status, origin)
                                  values (now(), 'expense', 5, 1, 'confirmed', 'manual') returning id""")).scalar()
            c.execute(text("insert into postings(txn_id, account_id, amount) values (:t, 1, 0)"), {"t": t})


def test_invalid_kind_and_status_rejected(db):
    with pytest.raises(DBAPIError, match="transactions_kind_check"):
        _insert_txn(db.migrator, kind="income")
    with pytest.raises(DBAPIError, match="transactions_status_check"):
        _insert_txn(db.migrator, status="done")


# --- TK-006a: LedgerService.create_expense -------------------------------------

import threading  # noqa: E402

from app.errors import ApiError  # noqa: E402
from app.services import ledger  # noqa: E402
from app.services.merchants import normalize_merchant  # noqa: E402


def acct(db, name):
    return q(db.migrator, "select id from accounts where name=:n", n=name)[0][0]


def test_expense_posts_two_balanced_postings_and_lowers_source(db):
    dana = acct(db, "DANA")
    with db.app.begin() as c:
        txn = ledger.create_expense(c, amount=18000, account_id=dana)
    rows = q(db.migrator, "select a.name, p.amount from postings p join accounts a on a.id=p.account_id where txn_id=:t order by p.id", t=txn["id"])
    assert rows == [("uncategorized", 18000), ("DANA", -18000)]
    t = q(db.migrator, "select origin, status, kind, finalized_at is not null from transactions where id=:t", t=txn["id"])
    assert t == [("manual", "confirmed", "expense", True)]
    with db.app.connect() as c:
        assert ledger.account_balance(c, dana) == -18000


def test_expense_uses_chosen_category_expense_account(db):
    dana = acct(db, "DANA")
    with db.migrator.begin() as c:
        eid = c.execute(text("insert into accounts(name,type) values ('beban_makan','expense') returning id")).scalar()
        cid = c.execute(text("insert into categories(name, expense_account_id) values ('Makan', :e) returning id"), {"e": eid}).scalar()
    with db.app.begin() as c:
        txn = ledger.create_expense(c, amount=5000, account_id=dana, category_id=cid)
    assert q(db.migrator, "select account_id, amount from postings where txn_id=:t order by id", t=txn["id"]) == [(eid, 5000), (dana, -5000)]
    assert txn["category_id"] == cid


@pytest.mark.parametrize("bad_account", ["SPayLater", "adjustment", "uncategorized"])
def test_expense_rejects_non_asset_source_without_trace(db, bad_account):
    with pytest.raises(ApiError) as e:
        with db.app.begin() as c:
            ledger.create_expense(c, amount=1000, account_id=acct(db, bad_account))
    assert e.value.status == 422 and "account_id" in e.value.fields
    assert q(db.migrator, "select count(*) from transactions") == [(0,)]
    assert q(db.migrator, "select count(*) from postings") == [(0,)]


def test_expense_rejects_unknown_account_and_category(db):
    with pytest.raises(ApiError) as e:
        with db.app.begin() as c:
            ledger.create_expense(c, amount=1000, account_id=999999)
    assert "account_id" in e.value.fields
    with pytest.raises(ApiError) as e:
        with db.app.begin() as c:
            ledger.create_expense(c, amount=1000, account_id=acct(db, "DANA"), category_id=999999)
    assert "category_id" in e.value.fields
    assert q(db.migrator, "select count(*) from transactions") == [(0,)]


@pytest.mark.parametrize("amount", [0, -5, 1.5, "100", None, True])
def test_expense_rejects_bad_amount(db, amount):
    with pytest.raises(ApiError) as e:
        with db.app.begin() as c:
            ledger.create_expense(c, amount=amount, account_id=acct(db, "DANA"))
    assert "amount" in e.value.fields
    assert q(db.migrator, "select count(*) from transactions") == [(0,)]


def test_merchant_label_variants_share_one_merchant(db):
    dana = acct(db, "DANA")
    with db.app.begin() as c:
        a = ledger.create_expense(c, amount=1000, account_id=dana, merchant="Kopi  X")
        b = ledger.create_expense(c, amount=1000, account_id=dana, merchant=" kopi x ")
    assert a["merchant_id"] == b["merchant_id"] is not None
    assert q(db.migrator, "select count(*) from merchants") == [(1,)]


def test_blank_merchant_means_no_merchant(db):
    with db.app.begin() as c:
        t = ledger.create_expense(c, amount=1000, account_id=acct(db, "DANA"), merchant="   ")
    assert t["merchant_id"] is None


def test_normalize_merchant_rules():
    assert normalize_merchant("  Kopi   X ") == "kopi x"
    assert normalize_merchant("KOPI\tX") == "kopi x"
    assert normalize_merchant("ＫＯＰＩ X") == "kopi x"
    assert normalize_merchant("") == ""


def test_concurrent_captures_same_account_both_succeed(db):
    dana = acct(db, "DANA")
    errors = []

    def work(n):
        try:
            for _ in range(5):
                with db.app.begin() as c:
                    ledger.create_expense(c, amount=n, account_id=dana)
        except Exception as e:  # pragma: no cover
            errors.append(e)

    ts = [threading.Thread(target=work, args=(n,)) for n in (1000, 2000)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert errors == []
    with db.app.connect() as c:
        assert ledger.account_balance(c, dana) == -(5 * 1000 + 5 * 2000)
    assert q(db.migrator, "select count(*) from transactions") == [(10,)]


# --- TK-101: trigger komposisi, sum = 0, finalisasi ------------------------------

from sqlalchemy.engine import Engine  # noqa: E402


def sqlstate(exc) -> str:
    return exc.value.orig.sqlstate


def new_txn(c, status="confirmed", fin=False, amount=1000):
    return c.execute(
        text(
            """insert into transactions(occurred_at, kind, amount, account_id, status, origin, finalized_at)
               values (now(), 'expense', :a, (select id from accounts where name='DANA'), :s, 'manual',
                       case when :f then now() end) returning id"""
        ),
        {"a": amount, "s": status, "f": fin},
    ).scalar()


def post(c, txn, account, amount):
    c.execute(text("insert into postings(txn_id, account_id, amount) values (:t, (select id from accounts where name=:n), :m)"),
              {"t": txn, "n": account, "m": amount})


def finalize(c, txn):
    c.execute(text("update transactions set finalized_at = now() where id=:t"), {"t": txn})


def test_unbalanced_confirmed_rejected_at_commit(db):
    with pytest.raises(DBAPIError) as e:
        with db.migrator.begin() as c:
            t = new_txn(c)
            post(c, t, "DANA", -1000)
            post(c, t, "uncategorized", 999)
            finalize(c, t)
    assert sqlstate(e) == "MQ001"
    assert q(db.migrator, "select count(*) from transactions") == [(0,)]


def test_confirmed_without_postings_rejected(db):
    with pytest.raises(DBAPIError) as e:
        with db.migrator.begin() as c:
            new_txn(c)
    assert sqlstate(e) == "MQ001"


def test_confirmed_with_single_posting_rejected(db):
    with pytest.raises(DBAPIError) as e:
        with db.migrator.begin() as c:
            t = new_txn(c)
            post(c, t, "DANA", -1000)
            finalize(c, t)
    assert sqlstate(e) == "MQ001"


def test_confirmed_without_finalized_at_rejected(db):
    with pytest.raises(DBAPIError) as e:
        with db.migrator.begin() as c:
            t = new_txn(c)
            post(c, t, "DANA", -1000)
            post(c, t, "uncategorized", 1000)
    assert sqlstate(e) == "MQ001"


@pytest.mark.parametrize("status", ["needs_review", "rejected"])
def test_non_confirmed_with_finalized_at_rejected(db, status):
    # CHECK constraint juga menolak; keduanya cukup, yang penting tidak lolos
    with pytest.raises(DBAPIError):
        with db.migrator.begin() as c:
            new_txn(c, status=status, fin=True)


@pytest.mark.parametrize("status", ["needs_review", "rejected"])
def test_non_confirmed_with_postings_rejected_by_guard(db, status):
    with pytest.raises(DBAPIError) as e:
        with db.migrator.begin() as c:
            t = new_txn(c, status=status)
            post(c, t, "DANA", -1000)
    assert sqlstate(e) == "MQ003"


def test_balanced_confirmed_passes_in_one_transaction(db):
    with db.migrator.begin() as c:
        t = new_txn(c)
        post(c, t, "DANA", -1000)
        post(c, t, "uncategorized", 1000)
        finalize(c, t)
    assert q(db.migrator, "select count(*) from postings") == [(2,)]


def test_review_confirm_sequence_in_one_transaction_passes(db):
    with db.migrator.begin() as c:
        t = new_txn(c, status="needs_review")
    with db.migrator.begin() as c:
        c.execute(text("update transactions set status='confirmed' where id=:t"), {"t": t})
        post(c, t, "DANA", -1000)
        post(c, t, "uncategorized", 1000)
        finalize(c, t)
    assert q(db.migrator, "select status, finalized_at is not null from transactions") == [("confirmed", True)]


def test_posting_to_finalized_txn_rejected_same_and_other_transaction(db):
    with db.migrator.begin() as c:
        t = new_txn(c)
        post(c, t, "DANA", -1000)
        post(c, t, "uncategorized", 1000)
        finalize(c, t)
        with pytest.raises(DBAPIError) as e:  # DB transaction yang sama
            with c.begin_nested():
                post(c, t, "DANA", -5)
        assert sqlstate(e) == "MQ003"
    with pytest.raises(DBAPIError) as e:  # DB transaction lain
        with db.migrator.begin() as c:
            post(c, t, "DANA", -5)
    assert sqlstate(e) == "MQ003"
    assert q(db.migrator, "select count(*) from postings") == [(2,)]


def test_app_role_cannot_bypass_via_other_connection(db):
    with db.app.begin() as c:
        t = ledger.create_expense(c, amount=1000, account_id=acct(db, "DANA"))
    with pytest.raises(DBAPIError) as e:
        with db.app.begin() as c:
            post(c, t["id"], "DANA", -1)
    assert sqlstate(e) == "MQ003"


def test_indexes_exist(db):
    idx = {r[0] for r in q(db.migrator, "select indexname from pg_indexes where schemaname='public'")}
    assert {"postings_account_txn_idx", "transactions_occurred_at_idx"} <= idx


# --- TK-102a: append-only, tanpa DELETE transaksi, kolom terkunci ----------------


def make_final(db, **kw):
    with db.app.begin() as c:
        return ledger.create_expense(c, amount=1000, account_id=acct(db, "DANA"), **kw)


def fails(engine, sql, code="MQ002", **p):
    with pytest.raises(DBAPIError) as e:
        with engine.begin() as c:
            c.execute(text(sql), p)
    assert sqlstate(e) == code


@pytest.mark.parametrize("role", ["migrator", "app"])
def test_postings_update_delete_truncate_rejected(db, role):
    make_final(db)
    eng = getattr(db, role)
    if role == "migrator":  # role aplikasi juga ditolak oleh hak (TK-102c)
        fails(eng, "update postings set amount = amount")
        fails(eng, "delete from postings")
        fails(eng, "truncate postings")
    assert q(db.migrator, "select count(*) from postings") == [(2,)]


def test_transactions_delete_truncate_rejected_for_all_statuses(db):
    final = make_final(db)
    with db.migrator.begin() as c:
        nr = new_txn(c, status="needs_review")
        rj = new_txn(c, status="rejected")
    for tid in (final["id"], nr, rj):
        fails(db.migrator, "delete from transactions where id=:i", i=tid)
    fails(db.migrator, "truncate transactions cascade")
    assert q(db.migrator, "select count(*) from transactions") == [(3,)]


@pytest.mark.parametrize("col,val", [
    ("occurred_at", "now() + interval '1 day'"),
    ("amount", "amount + 1"),
    ("account_id", "(select id from accounts where name='Tunai')"),
    ("kind", "'transfer'"),
    ("category_id", "null"),
    ("counter_account_id", "(select id from accounts where name='Tunai')"),
])
def test_confirmed_ledger_columns_locked(db, col, val):
    t = make_final(db)
    fails(db.migrator, f"update transactions set {col} = {val} where id=:i", i=t["id"])


def test_note_and_merchant_still_editable_on_confirmed(db):
    t = make_final(db)
    with db.app.begin() as c:
        c.execute(text("update transactions set note='ubah' where id=:i"), {"i": t["id"]})
        mid = c.execute(text("insert into merchants(name,name_norm) values ('X','x') returning id")).scalar()
        c.execute(text("update transactions set merchant_id=:m where id=:i"), {"m": mid, "i": t["id"]})
    assert q(db.migrator, "select note from transactions where id=:i", i=t["id"]) == [("ubah",)]


@pytest.mark.parametrize("status", ["confirmed", "needs_review"])
def test_origin_immutable_always(db, status):
    with db.migrator.begin() as c:
        t = new_txn(c, status="needs_review")
    if status == "confirmed":
        t = make_final(db)["id"]
    fails(db.migrator, "update transactions set origin='import' where id=:i", i=t)


def test_finalized_at_cannot_change_or_clear(db):
    t = make_final(db)
    fails(db.migrator, "update transactions set finalized_at = now() + interval '1 hour' where id=:i", i=t["id"])
    fails(db.migrator, "update transactions set finalized_at = null where id=:i", i=t["id"])


def test_created_at_immutable(db):
    t = make_final(db)
    fails(db.migrator, "update transactions set created_at = now() - interval '9 days' where id=:i", i=t["id"])


def test_finalized_at_set_once_from_null_on_confirmed(db):
    with db.migrator.begin() as c:
        t = new_txn(c)
        post(c, t, "DANA", -1000)
        post(c, t, "uncategorized", 1000)
        finalize(c, t)  # null -> terisi lolos
    fails(db.migrator, "update transactions set finalized_at = now() where id=:i", i=t)


def test_status_transitions(db):
    with db.migrator.begin() as c:
        a = new_txn(c, status="needs_review")
        b = new_txn(c, status="needs_review")
        r = new_txn(c, status="rejected")
    fails(db.migrator, "update transactions set status='rejected' where id=:i", i=make_final(db)["id"])
    fails(db.migrator, "update transactions set status='needs_review' where id=:i", i=r)
    fails(db.migrator, "update transactions set status='confirmed' where id=:i", i=r)
    with db.migrator.begin() as c:
        c.execute(text("update transactions set status='rejected' where id=:i"), {"i": b})
    with db.migrator.begin() as c:  # needs_review -> confirmed + category diisi bersamaan + posting
        cat = c.execute(text("select id from categories limit 1")).scalar()
        c.execute(text("update transactions set status='confirmed', category_id=:c where id=:i"), {"c": cat, "i": a})
        post(c, a, "DANA", -1000)
        post(c, a, "uncategorized", 1000)
        finalize(c, a)
    assert q(db.migrator, "select status, category_id is not null from transactions where id=:i", i=a) == [("confirmed", True)]


# --- TK-102b: constraint reversal ---------------------------------------------------


def reverse_sql(c, target, occurred="same", negate=True, amount=None):
    """Sisipkan reversal mentah (tanpa service) untuk menguji constraint DB."""
    oc = "t.occurred_at" if occurred == "same" else "t.occurred_at + interval '1 day'"
    rid = c.execute(
        text(
            f"""insert into transactions(occurred_at, kind, amount, account_id, counter_account_id,
                                         status, origin, reverses_txn_id)
                select {oc}, 'reversal', coalesce(:amt, t.amount), t.account_id, t.counter_account_id,
                       'confirmed', 'manual', t.id from transactions t where t.id = :t returning id"""
        ),
        {"t": target, "amt": amount},
    ).scalar()
    sign = -1 if negate else 1
    c.execute(
        text("insert into postings(txn_id, account_id, amount) select :r, account_id, :s * amount from postings where txn_id=:t"),
        {"r": rid, "t": target, "s": sign},
    )
    c.execute(text("update transactions set finalized_at=now() where id=:r"), {"r": rid})
    return rid


def test_reversal_ok_and_nets_balance_to_zero(db):
    t = make_final(db)
    with db.migrator.begin() as c:
        reverse_sql(c, t["id"])
    with db.app.connect() as c:
        assert ledger.account_balance(c, acct(db, "DANA")) == 0


def test_second_reversal_of_same_txn_rejected(db):
    t = make_final(db)
    with db.migrator.begin() as c:
        reverse_sql(c, t["id"])
    with pytest.raises(DBAPIError, match="transactions_reverses_unique"):
        with db.migrator.begin() as c:
            reverse_sql(c, t["id"])


def test_reversal_of_reversal_rejected(db):
    t = make_final(db)
    with db.migrator.begin() as c:
        r = reverse_sql(c, t["id"])
    with pytest.raises(DBAPIError) as e:
        with db.migrator.begin() as c:
            reverse_sql(c, r)
    assert sqlstate(e) == "MQ004"


def test_reversal_of_non_confirmed_rejected(db):
    with db.migrator.begin() as c:
        t = new_txn(c, status="needs_review")
    with pytest.raises(DBAPIError) as e:
        with db.migrator.begin() as c:
            c.execute(text("""insert into transactions(occurred_at, kind, amount, account_id, status, origin, reverses_txn_id)
                              select occurred_at, 'reversal', amount, account_id, 'confirmed', 'manual', id
                              from transactions where id=:t"""), {"t": t})
    assert sqlstate(e) == "MQ004"


def test_reversal_with_different_occurred_at_rejected(db):
    t = make_final(db)
    with pytest.raises(DBAPIError) as e:
        with db.migrator.begin() as c:
            reverse_sql(c, t["id"], occurred="other")
    assert sqlstate(e) == "MQ004"


def test_reversal_amount_must_match_target(db):
    t = make_final(db)
    with pytest.raises(DBAPIError) as e:
        with db.migrator.begin() as c:
            reverse_sql(c, t["id"], amount=1)
    assert sqlstate(e) == "MQ004"


def test_reversal_postings_must_be_exact_negation(db):
    t = make_final(db)
    with pytest.raises(DBAPIError) as e:  # seimbang tapi bukan negasi (posting sama tanda)
        with db.migrator.begin() as c:
            reverse_sql(c, t["id"], negate=False)
    assert sqlstate(e) == "MQ001"


def test_kind_reversal_iff_reverses_txn_id(db):
    t = make_final(db)
    with pytest.raises(DBAPIError, match="transactions_reversal_link"):
        with db.migrator.begin() as c:
            c.execute(text("""insert into transactions(occurred_at, kind, amount, account_id, status, origin)
                              values (now(),'reversal',5,1,'needs_review','manual')"""))
    with pytest.raises(DBAPIError):  # trigger guard atau CHECK, keduanya menolak
        with db.migrator.begin() as c:
            c.execute(text("""insert into transactions(occurred_at, kind, amount, account_id, status, origin, reverses_txn_id)
                              values (now(),'expense',5,1,'needs_review','manual',:t)"""), {"t": t["id"]})


# --- TK-102c: role database -------------------------------------------------------------


def denied(engine, sql, **p):
    with pytest.raises(DBAPIError) as e:
        with engine.begin() as c:
            c.execute(text(sql), p)
    assert sqlstate(e) == "42501", sqlstate(e)  # insufficient_privilege: ditolak hak, bukan trigger


def test_app_role_denied_by_privilege_on_ledger_tables(db):
    make_final(db)
    denied(db.app, "update postings set amount = amount")
    denied(db.app, "delete from postings")
    denied(db.app, "truncate postings")
    denied(db.app, "delete from transactions")
    denied(db.app, "truncate transactions")


def test_app_role_can_update_transactions_and_manage_sessions(db):
    t = make_final(db)
    with db.app.begin() as c:
        c.execute(text("update transactions set note='ok' where id=:i"), {"i": t["id"]})
        c.execute(text("insert into sessions(token_hash, expires_at) values ('h', now())"))
        c.execute(text("update sessions set expires_at = now() where token_hash='h'"))
        c.execute(text("delete from sessions"))


def test_app_role_cannot_alter_schema_or_triggers(db):
    denied(db.app, "alter table postings disable trigger all")
    denied(db.app, "drop trigger postings_guard on postings")
    denied(db.app, "create table x(i int)")
    denied(db.app, "update accounts set name='x'")
    denied(db.app, "delete from accounts")


def test_app_role_is_not_privileged(db):
    row = q(db.app, "select rolsuper, rolcreatedb, rolcreaterole from pg_roles where rolname=current_user")
    assert row == [(False, False, False)]
