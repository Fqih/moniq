#!/bin/sh
# Dump PostgreSQL lalu enkripsi (gpg simetris, AES256) sebelum berkas dibuat di disk.
# Kunci: BACKUP_ENC_KEY atau BACKUP_ENC_KEY_FILE (terpisah dari PAYLOAD_ENC_KEY). Tidak pernah dicetak.
# Env: BACKUP_KEEP (default 14), COMPOSE (default "docker compose"), BACKUP_DIR (default ./backups), DB_SERVICE (default db).
set -eu
umask 077
DC="${COMPOSE:-docker compose}"
DIR="${BACKUP_DIR:-./backups}"
SVC="${DB_SERVICE:-db}"

if [ -n "${BACKUP_ENC_KEY_FILE:-}" ]; then
  [ -r "$BACKUP_ENC_KEY_FILE" ] || { echo "BACKUP_ENC_KEY_FILE tidak terbaca" >&2; exit 1; }
  KEY=$(cat "$BACKUP_ENC_KEY_FILE")
else
  KEY="${BACKUP_ENC_KEY:-}"
fi
[ -n "$KEY" ] || { echo "BACKUP_ENC_KEY kosong" >&2; exit 1; }

mkdir -p "$DIR"
OUT="$DIR/moniq-$(date +%Y%m%d-%H%M%S).sql.gpg"
TMP="$OUT.partial"
trap 'rm -f "$TMP"' EXIT

# passphrase lewat fd 3, bukan argv/env proses anak
$DC exec -T "$SVC" pg_dump -U moniq_migrator -d moniq \
  | gpg --batch --yes --quiet --pinentry-mode loopback --passphrase-fd 3 \
        --symmetric --cipher-algo AES256 -o "$TMP" 3<<KEYEOF
$KEY
KEYEOF
[ -s "$TMP" ] || { echo "backup kosong, dibatalkan" >&2; exit 1; }
mv "$TMP" "$OUT"
trap - EXIT
# retensi: simpan BACKUP_KEEP berkas terbaru (default 14)
KEEP="${BACKUP_KEEP:-14}"
ls -1t "$DIR"/moniq-*.sql.gpg 2>/dev/null | tail -n +"$((KEEP + 1))" | while read -r old; do rm -f -- "$old"; done
echo "backup: $OUT"
