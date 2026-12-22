#!/usr/bin/env bash
# Uji install.sh di laptop: image lokal, direktori sementara, port dan project terpisah dari stack dev.
# Tag image dan project Compose unik per run; hanya artefak buatan run ini yang dihapus (juga saat gagal).
# Tidak menyentuh DB/volume/tag image dev. Data sintetis saja.
set -euo pipefail
cd "$(dirname "$0")/../.."
REG=moniq-local; VER="itest-$$-$(date +%s)"; PORT=${ITEST_PORT:-$(python3 -c "import socket;s=socket.socket();s.bind(('127.0.0.1',0));print(s.getsockname()[1])")}
TMP=$(mktemp -d)
export MONIQ_DIR="$TMP/moniq" MONIQ_REGISTRY=$REG MONIQ_VERSION=$VER APP_ORIGIN="http://localhost:$PORT" PROXY_PORT=$PORT
export MONIQ_NO_PULL=1 MONIQ_SKIP_OS_CHECK=1 COMPOSE_PROJECT_NAME="moniq-itest-$$"
PASS="itest-password-$RANDOM$RANDOM"
printf '%s\n' "$PASS" > "$TMP/pw"; export MONIQ_PASSWORD_FILE="$TMP/pw"
cleanup() {
  docker compose -f "$MONIQ_DIR/docker-compose.yml" --env-file "$MONIQ_DIR/.env" --env-file "$MONIQ_DIR/release.env" down -v >/dev/null 2>&1 || true
  docker rmi "$REG/moniq-api:$VER" "$REG/moniq-web:$VER" >/dev/null 2>&1 || true
  rm -rf "$TMP"
}
trap cleanup EXIT
trap 'exit 1' INT TERM
fail() { echo "FAIL: $*"; exit 1; }

# ITEST_API_ARCHIVE/ITEST_WEB_ARCHIVE: arsip OCI hasil build rilis dipakai apa adanya (tanpa build ulang)
if [ -n "${ITEST_API_ARCHIVE:-}" ] && [ -n "${ITEST_WEB_ARCHIVE:-}" ]; then
  skopeo copy -q "oci-archive:$ITEST_API_ARCHIVE" "docker-daemon:$REG/moniq-api:$VER"
  skopeo copy -q "oci-archive:$ITEST_WEB_ARCHIVE" "docker-daemon:$REG/moniq-web:$VER"
else
  docker build -q -t $REG/moniq-api:$VER backend >/dev/null
  docker build -q -t $REG/moniq-web:$VER frontend >/dev/null
fi

# tanpa build di host: compose rilis tidak boleh punya 'build:'
! grep -q '^\s*build:' ops/release/docker-compose.yml || fail "compose rilis memakai build"

OUT=$(./install.sh install 2>&1) || { echo "$OUT"; fail "install gagal"; }
[ "$(stat -c %a "$MONIQ_DIR/.env")" = 600 ] || fail "izin .env bukan 600"
[ "$(stat -c %a "$MONIQ_DIR/backup.key")" = 600 ] || fail "izin backup.key bukan 600"
# tidak ada secret/password di output
for secret in "$PASS" "$(sed -n 's/^SESSION_SECRET=//p' "$MONIQ_DIR/.env")" "$(sed -n 's/^APP_DB_PASSWORD=//p' "$MONIQ_DIR/.env")" \
              "$(sed -n 's/^MIGRATOR_DB_PASSWORD=//p' "$MONIQ_DIR/.env")" "$(cat "$MONIQ_DIR/backup.key")"; do
  case "$OUT" in *"$secret"*) fail "secret tercetak di output";; esac
done
grep -q '^AUTH_PASSWORD_HASH='"'"'\$argon2' "$MONIQ_DIR/.env" || fail "hash argon2 tidak ada"
! grep -q "$PASS" "$MONIQ_DIR/.env" || fail "password polos ada di .env"

J="$TMP/jar"
code=$(curl -s -c "$J" -o /dev/null -w '%{http_code}' -H "Origin: $APP_ORIGIN" -H 'Content-Type: application/json' \
  -d "{\"password\":\"$PASS\"}" "http://127.0.0.1:$PORT/api/v1/auth/login")
[ "$code" = 200 ] || fail "login $code"
code=$(curl -s -b "$J" -o /dev/null -w '%{http_code}' -H "Origin: $APP_ORIGIN" -H 'Content-Type: application/json' \
  -d '{"amount":4321,"account_id":2}' "http://127.0.0.1:$PORT/api/v1/transactions")
[ "$code" = 201 ] || fail "capture $code"

# idempoten: .env dan volume tidak berubah
envhash() { sha256sum < "$MONIQ_DIR/.env" | cut -c1-64; }
before=$(sha256sum "$MONIQ_DIR/.env" "$MONIQ_DIR/backup.key" | sha256sum); h1=$(envhash)
./install.sh install >/dev/null 2>&1 || fail "install ulang gagal"
h2=$(envhash)
echo ".env sha256 run1=$h1 run2=$h2"
[ "$h1" = "$h2" ] || fail ".env berubah di run kedua"
[ "$before" = "$(sha256sum "$MONIQ_DIR/.env" "$MONIQ_DIR/backup.key" | sha256sum)" ] || fail ".env/backup.key berubah"
cnt() { docker compose -f "$MONIQ_DIR/docker-compose.yml" --env-file "$MONIQ_DIR/.env" --env-file "$MONIQ_DIR/release.env" exec -T db psql -qtA -U moniq_migrator -d "${1:-moniq}" -c "$2"; }
[ "$(cnt moniq 'select count(*) from transactions')" = 1 ] || fail "data hilang setelah install ulang"

# bind loopback saja (kolom alamat lokal)
addrs=$(ss -ltnH "sport = :$PORT" | awk '{print $4}')
[ -n "$addrs" ] || fail "port tidak listen"
for a in $addrs; do case "$a" in 127.0.0.1:*) ;; *) fail "port terbuka di luar loopback: $a";; esac; done

# upgrade (tag sama, uji jalur) mempertahankan data dan membuat backup
./install.sh upgrade >/dev/null 2>&1 || fail "upgrade gagal"
[ "$(cnt moniq 'select count(*) from transactions')" = 1 ] || fail "data hilang setelah upgrade"
ls "$MONIQ_DIR"/backups/moniq-*.sql.gpg >/dev/null 2>&1 || fail "backup upgrade tidak ada"

# backup + restore ke DB sementara cocok
./install.sh backup >/dev/null 2>&1 || fail "backup gagal"
f=$(ls -t "$MONIQ_DIR"/backups/moniq-*.sql.gpg | head -n1)
./install.sh restore "$f" moniq_restore_inst >/dev/null 2>&1 || fail "restore gagal"
[ "$(cnt moniq_restore_inst 'select count(*) from transactions')" = 1 ] || fail "hasil restore tidak cocok"
# restore menimpa DB hidup ditolak tanpa konfirmasi
if ./install.sh restore "$f" moniq >/dev/null 2>&1; then fail "restore menimpa DB hidup tanpa konfirmasi"; fi
# tag 'latest' ditolak
if MONIQ_VERSION=latest ./install.sh upgrade >/dev/null 2>&1; then fail "tag latest diterima"; fi
echo "OK: install bersih, idempoten, tanpa secret di output, loopback, upgrade/backup/restore"
