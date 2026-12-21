#!/bin/sh
# Pulihkan backup terenkripsi ke database SEMENTARA (aman, default).
#   ops/restore.sh <berkas.sql.gpg> [nama_db_sementara]
# Menimpa DB hidup butuh konfirmasi eksplisit:
#   MONIQ_RESTORE_LIVE=ya-timpa ops/restore.sh <berkas> moniq
set -eu
umask 077
DC="${COMPOSE:-docker compose}"
SVC="${DB_SERVICE:-db}"
FILE="${1:?pakai: restore.sh <berkas.sql.gpg> [nama_db]}"
TARGET="${2:-moniq_restore_tmp}"

[ -r "$FILE" ] || { echo "berkas tidak terbaca" >&2; exit 1; }
if [ -n "${BACKUP_ENC_KEY_FILE:-}" ]; then KEY=$(cat "$BACKUP_ENC_KEY_FILE"); else KEY="${BACKUP_ENC_KEY:-}"; fi
[ -n "$KEY" ] || { echo "BACKUP_ENC_KEY kosong" >&2; exit 1; }
case "$TARGET" in *[!a-zA-Z0-9_]*|"") echo "nama DB tidak valid" >&2; exit 1;; esac
if [ "$TARGET" = moniq ] && [ "${MONIQ_RESTORE_LIVE:-}" != "ya-timpa" ]; then
  echo "menolak menimpa DB hidup 'moniq' tanpa MONIQ_RESTORE_LIVE=ya-timpa" >&2
  exit 1
fi

PSQL="$DC exec -T $SVC psql -q -v ON_ERROR_STOP=1 -U moniq_migrator"
# dekripsi dulu ke stdout; gagal (kunci salah) berhenti sebelum menyentuh DB
PLAIN=$(mktemp); trap 'rm -f "$PLAIN"' EXIT
gpg --batch --quiet --pinentry-mode loopback --passphrase-fd 3 -d "$FILE" > "$PLAIN" 3<<KEYEOF
$KEY
KEYEOF
[ -s "$PLAIN" ] || { echo "dekripsi gagal" >&2; exit 1; }

if [ "$TARGET" = moniq ]; then
  $PSQL -d postgres -c "DROP DATABASE IF EXISTS moniq WITH (FORCE)" -c "CREATE DATABASE moniq"
else
  $PSQL -d postgres -c "DROP DATABASE IF EXISTS $TARGET" -c "CREATE DATABASE $TARGET"
fi
$PSQL -d "$TARGET" < "$PLAIN" >/dev/null
echo "restore selesai ke database: $TARGET"
