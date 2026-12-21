CREATE TABLE accounts (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name       text NOT NULL UNIQUE,
    type       text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT accounts_type_check CHECK (type IN ('asset', 'liability', 'equity', 'expense'))
);

CREATE TABLE categories (
    id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name               text NOT NULL UNIQUE,
    expense_account_id bigint NOT NULL UNIQUE REFERENCES accounts (id)
);

CREATE TABLE merchants (
    id                  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name                text NOT NULL,
    name_norm           text NOT NULL UNIQUE,
    default_category_id bigint REFERENCES categories (id)
);

CREATE TABLE transactions (
    id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    occurred_at        timestamptz NOT NULL,
    kind               text NOT NULL,
    amount             bigint NOT NULL,
    account_id         bigint NOT NULL REFERENCES accounts (id),
    counter_account_id bigint REFERENCES accounts (id),
    merchant_id        bigint REFERENCES merchants (id),
    category_id        bigint REFERENCES categories (id),
    status             text NOT NULL,
    origin             text NOT NULL,
    finalized_at       timestamptz,
    note               text,
    reverses_txn_id    bigint REFERENCES transactions (id),
    created_at         timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT transactions_kind_check CHECK (kind IN
        ('expense', 'transfer', 'opening_balance', 'liability_payment', 'adjustment', 'reversal')),
    CONSTRAINT transactions_status_check CHECK (status IN ('needs_review', 'confirmed', 'rejected')),
    CONSTRAINT transactions_origin_check CHECK (origin IN ('manual', 'import')),
    CONSTRAINT transactions_amount_positive CHECK (amount > 0),
    CONSTRAINT transactions_counter_differs CHECK (counter_account_id IS NULL OR counter_account_id <> account_id),
    CONSTRAINT transactions_counter_by_kind CHECK (
        CASE WHEN kind IN ('transfer', 'liability_payment') THEN counter_account_id IS NOT NULL
             WHEN kind IN ('expense', 'opening_balance', 'adjustment') THEN counter_account_id IS NULL
             ELSE true END),
    CONSTRAINT transactions_finalized_only_confirmed CHECK (status = 'confirmed' OR finalized_at IS NULL)
);

CREATE TABLE postings (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    txn_id      bigint NOT NULL REFERENCES transactions (id),
    account_id  bigint NOT NULL REFERENCES accounts (id),
    amount      bigint NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT postings_amount_nonzero CHECK (amount <> 0)
);

-- Seed: tepat 7 akun (semua asset dianggap likuid, A-14)
INSERT INTO accounts (name, type) VALUES
    ('Livin'' by Mandiri', 'asset'),
    ('DANA', 'asset'),
    ('Tunai', 'asset'),
    ('SPayLater', 'liability'),
    ('opening_balance', 'equity'),
    ('adjustment', 'equity'),
    ('uncategorized', 'expense');

INSERT INTO categories (name, expense_account_id)
SELECT 'uncategorized', id FROM accounts WHERE name = 'uncategorized';

-- Hak minimum role aplikasi. Pembatasan ledger (trigger, REVOKE lanjutan) di TK-101..102c.
-- UPDATE(id) hanya agar SELECT ... FOR UPDATE (penguncian akun) diizinkan; id identity ALWAYS tidak bisa diubah.
GRANT SELECT, INSERT ON accounts TO moniq_app;
GRANT UPDATE (id) ON accounts TO moniq_app;
GRANT SELECT, INSERT ON categories TO moniq_app;
GRANT SELECT, INSERT, UPDATE ON merchants TO moniq_app;
GRANT SELECT, INSERT, UPDATE ON transactions TO moniq_app;
GRANT SELECT, INSERT ON postings TO moniq_app;
GRANT USAGE ON SEQUENCE accounts_id_seq, categories_id_seq, merchants_id_seq,
    transactions_id_seq, postings_id_seq TO moniq_app;
