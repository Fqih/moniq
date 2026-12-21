"""LedgerService: satu-satunya penulis `postings`. Pemanggil mengelola DB transaction."""
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.errors import ApiError
from app.services import categorization
from app.services.merchants import normalize_merchant


def _invalid(field: str, msg: str) -> ApiError:
    return ApiError(422, "validation_error", "input tidak valid", {field: msg})


def _check_amount(amount) -> None:
    if type(amount) is not int or amount <= 0:
        raise _invalid("amount", "harus bilangan bulat > 0")


def lock_accounts(conn: Connection, ids: list[int]) -> dict[int, str]:
    """Kunci akun asset/liability urut id (level 3 urutan kunci). Kembalikan {id: type}."""
    rows = conn.execute(
        text("SELECT id, type FROM accounts WHERE id = ANY(:ids) ORDER BY id FOR UPDATE"), {"ids": sorted(set(ids))}
    ).all()
    return {r[0]: r[1] for r in rows}


def _merchant_id(conn: Connection, label: str | None) -> int | None:
    norm = normalize_merchant(label or "")
    if not norm:
        return None
    return conn.execute(
        text(
            """INSERT INTO merchants(name, name_norm) VALUES (:n, :nn)
               ON CONFLICT (name_norm) DO UPDATE SET name = merchants.name RETURNING id"""
        ),
        {"n": label.strip(), "nn": norm},
    ).scalar_one()


def _insert_txn(conn: Connection, **v) -> dict:
    return dict(
        conn.execute(
            text(
                """INSERT INTO transactions
                     (occurred_at, kind, amount, account_id, counter_account_id, merchant_id,
                      category_id, status, origin, note, reverses_txn_id)
                   VALUES (COALESCE(:occurred_at, now()), :kind, :amount, :account_id, :counter_account_id,
                           :merchant_id, :category_id, 'confirmed', :origin, :note, :reverses_txn_id)
                   RETURNING id, occurred_at, kind, amount, account_id, counter_account_id,
                             merchant_id, category_id, status, origin, finalized_at, note,
                             reverses_txn_id, created_at"""
            ),
            {"counter_account_id": None, "merchant_id": None, "category_id": None, "note": None,
             "reverses_txn_id": None, "occurred_at": None, **v},
        ).mappings().one()
    )


def _post_and_finalize(conn: Connection, txn: dict, postings: list[tuple[int, int]]) -> dict:
    for account_id, amount in postings:
        conn.execute(
            text("INSERT INTO postings(txn_id, account_id, amount) VALUES (:t, :a, :m)"),
            {"t": txn["id"], "a": account_id, "m": amount},
        )
    txn["finalized_at"] = conn.execute(
        text("UPDATE transactions SET finalized_at = now() WHERE id = :t RETURNING finalized_at"), {"t": txn["id"]}
    ).scalar_one()
    return txn


def create_expense(
    conn: Connection,
    *,
    amount,
    account_id: int,
    occurred_at: datetime | None = None,
    merchant: str | None = None,
    note: str | None = None,
    category_id: int | None = None,
) -> dict:
    _check_amount(amount)
    locked = lock_accounts(conn, [account_id])
    if locked.get(account_id) != "asset":
        raise _invalid("account_id", "harus akun asset yang ada")
    # FR-6: kategori eksplisit menang; selain itu default merchant via alias persis; selain itu uncategorized.
    hit = categorization.by_alias(conn, merchant)
    chosen = category_id if category_id is not None else (hit.default_category_id if hit else None)
    cat = conn.execute(
        text("SELECT id, expense_account_id FROM categories WHERE id = COALESCE(:c, (SELECT id FROM categories WHERE name='uncategorized'))"),
        {"c": chosen},
    ).first()
    if cat is None:
        raise _invalid("category_id", "kategori tidak ada")
    txn = _insert_txn(
        conn, kind="expense", amount=amount, account_id=account_id, origin="manual",
        occurred_at=occurred_at, merchant_id=hit.merchant_id if hit else _merchant_id(conn, merchant),
        category_id=cat[0], note=note,
    )
    return _post_and_finalize(conn, txn, [(cat[1], amount), (account_id, -amount)])


def account_balance(conn: Connection, account_id: int) -> int:
    """Saldo tampilan: asset/expense = SUM, liability/equity = -SUM (A-15)."""
    row = conn.execute(
        text(
            """SELECT CASE WHEN a.type IN ('liability','equity') THEN -COALESCE(SUM(p.amount),0)
                           ELSE COALESCE(SUM(p.amount),0) END
               FROM accounts a
               LEFT JOIN postings p ON p.account_id = a.id
               LEFT JOIN transactions t ON t.id = p.txn_id AND t.status = 'confirmed'
               WHERE a.id = :a GROUP BY a.type"""
        ),
        {"a": account_id},
    ).first()
    return int(row[0]) if row else 0


def create_category(conn: Connection, name: str) -> dict:
    """Buat akun beban `beban:<nama>` dan kategori dalam satu DB transaction (A-2)."""
    name = " ".join(name.split())
    if not name:
        raise _invalid("name", "tidak boleh kosong")
    if conn.execute(text("SELECT 1 FROM categories WHERE lower(name) = lower(:n)"), {"n": name}).first():
        raise ApiError(409, "conflict", "kategori sudah ada")
    acc = conn.execute(
        text("INSERT INTO accounts(name, type) VALUES (:n, 'expense') ON CONFLICT (name) DO NOTHING RETURNING id"),
        {"n": f"beban:{name}"},
    ).scalar()
    if acc is None:
        raise ApiError(409, "conflict", "kategori sudah ada")
    return dict(
        conn.execute(
            text("INSERT INTO categories(name, expense_account_id) VALUES (:n, :a) RETURNING id, name"),
            {"n": name, "a": acc},
        ).mappings().one()
    )


def opening_balance(conn: Connection, *, account_id: int, amount, occurred_at: datetime | None = None) -> dict:
    """Saldo awal lewat posting. Asset: akun +amount. Liability (SPayLater): akun -amount (utang)."""
    _check_amount(amount)
    contra = conn.execute(text("SELECT id FROM accounts WHERE name = 'opening_balance'")).scalar_one()
    locked = lock_accounts(conn, [account_id])
    kind = locked.get(account_id)
    if kind not in ("asset", "liability"):
        raise _invalid("account_id", "hanya akun asset atau SPayLater")
    txn = _insert_txn(conn, kind="opening_balance", amount=amount, account_id=account_id,
                      origin="manual", occurred_at=occurred_at)
    sign = 1 if kind == "asset" else -1
    return _post_and_finalize(conn, txn, [(account_id, sign * amount), (contra, -sign * amount)])


def transfer(conn: Connection, *, from_account_id: int, to_account_id: int, amount,
             occurred_at: datetime | None = None) -> dict:
    _check_amount(amount)
    if from_account_id == to_account_id:
        raise _invalid("to_account_id", "harus beda dari akun asal")
    locked = lock_accounts(conn, [from_account_id, to_account_id])
    for field, acc in (("from_account_id", from_account_id), ("to_account_id", to_account_id)):
        if locked.get(acc) != "asset":
            raise _invalid(field, "harus akun asset yang ada")
    txn = _insert_txn(conn, kind="transfer", amount=amount, account_id=from_account_id,
                      counter_account_id=to_account_id, origin="manual", occurred_at=occurred_at)
    return _post_and_finalize(conn, txn, [(to_account_id, amount), (from_account_id, -amount)])


def liability_payment(conn: Connection, *, from_account_id: int, amount,
                      occurred_at: datetime | None = None) -> dict:
    """Bayar SPayLater dari akun kas. Nominal di atas utang ditolak 409 (AT-12, usulan sementara)."""
    _check_amount(amount)
    liab = conn.execute(text("SELECT id FROM accounts WHERE name = 'SPayLater' AND type = 'liability'")).scalar_one()
    locked = lock_accounts(conn, [from_account_id, liab])
    if locked.get(from_account_id) != "asset":
        raise _invalid("from_account_id", "harus akun asset yang ada")
    debt = account_balance(conn, liab)  # dihitung setelah kunci
    if amount > debt:
        raise ApiError(409, "conflict", "melebihi utang tercatat")
    txn = _insert_txn(conn, kind="liability_payment", amount=amount, account_id=from_account_id,
                      counter_account_id=liab, origin="manual", occurred_at=occurred_at)
    return _post_and_finalize(conn, txn, [(liab, amount), (from_account_id, -amount)])


def reverse(conn: Connection, txn_id: int) -> dict:
    """Reversal: transaksi baru dengan posting negasi; posting asal tidak disentuh (NFR-2)."""
    tgt = conn.execute(
        text(
            """SELECT id, occurred_at, kind, amount, account_id, counter_account_id, status
               FROM transactions WHERE id = :i FOR UPDATE"""
        ),
        {"i": txn_id},
    ).mappings().first()
    if tgt is None:
        raise ApiError(404, "not_found", "transaksi tidak ada")
    if tgt["status"] != "confirmed" or tgt["kind"] == "reversal":
        raise ApiError(409, "conflict", "transaksi tidak bisa dibalik")
    if conn.execute(text("SELECT 1 FROM transactions WHERE reverses_txn_id = :i"), {"i": txn_id}).first():
        raise ApiError(409, "conflict", "transaksi sudah dibalik")
    posts = conn.execute(
        text("SELECT account_id, amount FROM postings WHERE txn_id = :i ORDER BY id"), {"i": txn_id}
    ).all()
    lock_accounts(conn, [a for a, _ in posts if _is_balance_sheet(conn, a)])
    rev = _insert_txn(
        conn, kind="reversal", amount=tgt["amount"], account_id=tgt["account_id"],
        counter_account_id=tgt["counter_account_id"], origin="manual",
        occurred_at=tgt["occurred_at"], reverses_txn_id=txn_id,
    )
    return _post_and_finalize(conn, rev, [(a, -m) for a, m in posts])


def _is_balance_sheet(conn: Connection, account_id: int) -> bool:
    return conn.execute(text("SELECT type IN ('asset','liability') FROM accounts WHERE id = :a"), {"a": account_id}).scalar_one()
