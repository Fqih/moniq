CREATE TABLE merchant_alias (
    alias_norm  text PRIMARY KEY,
    merchant_id bigint NOT NULL REFERENCES merchants (id)
);
CREATE INDEX merchant_alias_merchant_idx ON merchant_alias (merchant_id);

GRANT SELECT, INSERT, UPDATE ON merchant_alias TO moniq_app;
