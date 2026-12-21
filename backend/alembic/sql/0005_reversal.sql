-- MQ004: reversal tidak sah.
ALTER TABLE transactions ADD CONSTRAINT transactions_reversal_link
    CHECK ((kind = 'reversal') = (reverses_txn_id IS NOT NULL));

ALTER TABLE transactions ADD CONSTRAINT transactions_reverses_unique UNIQUE (reverses_txn_id);

CREATE FUNCTION mq_trg_reversal_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    tgt transactions%ROWTYPE;
BEGIN
    IF NEW.reverses_txn_id IS NULL THEN
        RETURN NEW;
    END IF;
    SELECT * INTO tgt FROM transactions WHERE id = NEW.reverses_txn_id;
    IF NOT FOUND OR tgt.status <> 'confirmed' OR tgt.kind = 'reversal' THEN
        RAISE EXCEPTION 'reversal hanya untuk transaksi confirmed yang bukan reversal' USING ERRCODE = 'MQ004';
    END IF;
    IF NEW.occurred_at IS DISTINCT FROM tgt.occurred_at THEN
        RAISE EXCEPTION 'occurred_at reversal harus sama dengan transaksi asal' USING ERRCODE = 'MQ004';
    END IF;
    IF NEW.amount IS DISTINCT FROM tgt.amount OR NEW.account_id IS DISTINCT FROM tgt.account_id
       OR NEW.counter_account_id IS DISTINCT FROM tgt.counter_account_id THEN
        RAISE EXCEPTION 'nominal dan akun reversal harus sama dengan transaksi asal' USING ERRCODE = 'MQ004';
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER transactions_reversal_guard BEFORE INSERT ON transactions
    FOR EACH ROW EXECUTE FUNCTION mq_trg_reversal_guard();

-- Perluas pemeriksaan komposisi: posting reversal harus tepat negasi posting transaksi asal.
CREATE OR REPLACE FUNCTION mq_check_txn(p_txn bigint) RETURNS void LANGUAGE plpgsql AS $$
DECLARE
    t transactions%ROWTYPE;
    n integer;
    s bigint;
BEGIN
    SELECT * INTO t FROM transactions WHERE id = p_txn;
    IF NOT FOUND THEN
        RETURN;
    END IF;
    SELECT count(*), COALESCE(sum(amount), 0) INTO n, s FROM postings WHERE txn_id = p_txn;
    IF t.status = 'confirmed' THEN
        IF t.finalized_at IS NULL THEN
            RAISE EXCEPTION 'transaksi confirmed harus punya finalized_at' USING ERRCODE = 'MQ001';
        END IF;
        IF n < 2 THEN
            RAISE EXCEPTION 'transaksi confirmed butuh minimal dua posting' USING ERRCODE = 'MQ001';
        END IF;
        IF s <> 0 THEN
            RAISE EXCEPTION 'jumlah posting transaksi harus nol' USING ERRCODE = 'MQ001';
        END IF;
        IF t.reverses_txn_id IS NOT NULL AND (
            EXISTS (SELECT account_id, -amount FROM postings WHERE txn_id = t.reverses_txn_id
                    EXCEPT ALL SELECT account_id, amount FROM postings WHERE txn_id = p_txn)
            OR EXISTS (SELECT account_id, amount FROM postings WHERE txn_id = p_txn
                    EXCEPT ALL SELECT account_id, -amount FROM postings WHERE txn_id = t.reverses_txn_id)) THEN
            RAISE EXCEPTION 'posting reversal harus negasi posting transaksi asal' USING ERRCODE = 'MQ001';
        END IF;
    ELSIF t.finalized_at IS NOT NULL OR n > 0 THEN
        RAISE EXCEPTION 'transaksi % tidak boleh punya posting atau finalized_at', t.status USING ERRCODE = 'MQ001';
    END IF;
END $$;
