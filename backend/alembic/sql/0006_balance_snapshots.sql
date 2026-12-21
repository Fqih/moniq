-- Snapshot saldo riil manual. Sengaja tanpa kolom saldo buku; tidak pernah diubah (hak: SELECT, INSERT saja).
CREATE TABLE balance_snapshots (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account_id  bigint NOT NULL REFERENCES accounts (id),
    real_amount bigint NOT NULL,
    checked_at  timestamptz NOT NULL,
    note        text,
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX balance_snapshots_account_checked_idx ON balance_snapshots (account_id, checked_at DESC);

GRANT SELECT, INSERT ON balance_snapshots TO moniq_app;
GRANT USAGE ON SEQUENCE balance_snapshots_id_seq TO moniq_app;
