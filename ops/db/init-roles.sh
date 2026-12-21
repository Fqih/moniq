#!/bin/sh
# Dijalankan sekali oleh image postgres saat volume baru (docker-entrypoint-initdb.d).
# POSTGRES_USER (moniq_migrator) memiliki skema; moniq_app hanya diberi hak lewat migrasi.
set -eu
: "${APP_DB_PASSWORD:?APP_DB_PASSWORD kosong}"
psql -v ON_ERROR_STOP=1 -v app_pw="$APP_DB_PASSWORD" -U "$POSTGRES_USER" -d "$POSTGRES_DB" <<'SQL'
CREATE ROLE moniq_app LOGIN PASSWORD :'app_pw' NOSUPERUSER NOCREATEDB NOCREATEROLE;
REVOKE ALL ON DATABASE moniq FROM PUBLIC;
GRANT CONNECT ON DATABASE moniq TO moniq_app;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO moniq_app;
SQL
