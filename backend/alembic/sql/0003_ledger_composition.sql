-- Kode error khusus: MQ001 komposisi/sum, MQ003 posting ke transaksi bukan-terbuka.

CREATE FUNCTION mq_check_txn(p_txn bigint) RETURNS void LANGUAGE plpgsql AS $$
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
    ELSIF t.finalized_at IS NOT NULL OR n > 0 THEN
        RAISE EXCEPTION 'transaksi % tidak boleh punya posting atau finalized_at', t.status USING ERRCODE = 'MQ001';
    END IF;
END $$;

CREATE FUNCTION mq_trg_check_txn() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM mq_check_txn(NEW.id);
    RETURN NULL;
END $$;

CREATE FUNCTION mq_trg_check_posting() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM mq_check_txn(NEW.txn_id);
    RETURN NULL;
END $$;

CREATE CONSTRAINT TRIGGER transactions_composition
    AFTER INSERT OR UPDATE ON transactions
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION mq_trg_check_txn();

CREATE CONSTRAINT TRIGGER postings_composition
    AFTER INSERT OR UPDATE ON postings
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION mq_trg_check_posting();

-- Posting hanya ke transaksi confirmed yang belum final. Tanpa perbandingan waktu (AT-8).
CREATE FUNCTION mq_trg_posting_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    st text;
    fin timestamptz;
BEGIN
    SELECT status, finalized_at INTO st, fin FROM transactions WHERE id = NEW.txn_id;
    IF st IS DISTINCT FROM 'confirmed' OR fin IS NOT NULL THEN
        RAISE EXCEPTION 'posting hanya untuk transaksi confirmed yang belum final' USING ERRCODE = 'MQ003';
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER postings_guard BEFORE INSERT ON postings
    FOR EACH ROW EXECUTE FUNCTION mq_trg_posting_guard();

CREATE INDEX postings_account_txn_idx ON postings (account_id, txn_id);
CREATE INDEX transactions_occurred_at_idx ON transactions (occurred_at);
