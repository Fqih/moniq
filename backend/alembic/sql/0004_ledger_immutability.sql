-- MQ002: pelanggaran append-only / kolom terkunci.

CREATE FUNCTION mq_trg_deny() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% pada % ditolak (ledger append-only)', TG_OP, TG_TABLE_NAME USING ERRCODE = 'MQ002';
END $$;

CREATE TRIGGER postings_no_update_delete BEFORE UPDATE OR DELETE ON postings
    FOR EACH ROW EXECUTE FUNCTION mq_trg_deny();
CREATE TRIGGER postings_no_truncate BEFORE TRUNCATE ON postings
    FOR EACH STATEMENT EXECUTE FUNCTION mq_trg_deny();
CREATE TRIGGER transactions_no_delete BEFORE DELETE ON transactions
    FOR EACH ROW EXECUTE FUNCTION mq_trg_deny();
CREATE TRIGGER transactions_no_truncate BEFORE TRUNCATE ON transactions
    FOR EACH STATEMENT EXECUTE FUNCTION mq_trg_deny();

CREATE FUNCTION mq_trg_txn_locked() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.id IS DISTINCT FROM OLD.id OR NEW.created_at IS DISTINCT FROM OLD.created_at
       OR NEW.origin IS DISTINCT FROM OLD.origin THEN
        RAISE EXCEPTION 'id, created_at, dan origin tidak boleh berubah' USING ERRCODE = 'MQ002';
    END IF;

    IF NEW.status IS DISTINCT FROM OLD.status
       AND NOT (OLD.status = 'needs_review' AND NEW.status IN ('confirmed', 'rejected')) THEN
        RAISE EXCEPTION 'transisi status % -> % tidak sah', OLD.status, NEW.status USING ERRCODE = 'MQ002';
    END IF;

    IF OLD.status = 'confirmed' AND (
           NEW.occurred_at IS DISTINCT FROM OLD.occurred_at
        OR NEW.amount IS DISTINCT FROM OLD.amount
        OR NEW.account_id IS DISTINCT FROM OLD.account_id
        OR NEW.counter_account_id IS DISTINCT FROM OLD.counter_account_id
        OR NEW.kind IS DISTINCT FROM OLD.kind
        OR NEW.reverses_txn_id IS DISTINCT FROM OLD.reverses_txn_id
        OR NEW.category_id IS DISTINCT FROM OLD.category_id) THEN
        RAISE EXCEPTION 'kolom ledger transaksi confirmed terkunci' USING ERRCODE = 'MQ002';
    END IF;

    IF NEW.finalized_at IS DISTINCT FROM OLD.finalized_at
       AND (OLD.finalized_at IS NOT NULL OR NEW.finalized_at IS NULL OR NEW.status <> 'confirmed') THEN
        RAISE EXCEPTION 'finalized_at hanya boleh null -> terisi sekali pada transaksi confirmed' USING ERRCODE = 'MQ002';
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER transactions_locked BEFORE UPDATE ON transactions
    FOR EACH ROW EXECUTE FUNCTION mq_trg_txn_locked();
