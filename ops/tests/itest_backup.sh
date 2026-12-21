#!/bin/sh
# Uji integrasi backup.sh + restore.sh (data sintetis saja).
# Terisolasi: container Postgres, volume, dan jaringan milik run ini (nama unik, kredensial sintetis
# acak). Tidak membaca .env atau DATABASE_URL dan tidak menyentuh stack dev. Tidak butuh image
# aplikasi (hanya tabel probe), jadi tidak ada image yang dibuat.
set -eu
cd "$(dirname "$0")/../.."
unset DATABASE_URL MIGRATION_DATABASE_URL COMPOSE COMPOSE_PROJECT_NAME DB_SERVICE

RUN="itest-backup-$$-$(date +%s)"
CTR="moniq-$RUN-db"; NET="moniq-$RUN-net"; VOL="moniq-$RUN-data"
PW=$(od -An -N12 -tx1 /dev/urandom | tr -d ' \n')
TMP=$(mktemp -d)
LBL="moniq.itest=$RUN"
docker inspect "$CTR" >/dev/null 2>&1 && { echo "FAIL: $CTR sudah ada"; exit 1; }
cleanup() {
  set +e
  docker rm -f -v "$CTR" >/dev/null 2>&1
  docker volume rm "$VOL" >/dev/null 2>&1
  docker network rm "$NET" >/dev/null 2>&1
  rm -rf "$TMP"
}
trap cleanup EXIT
trap 'exit 1' INT TERM

# pembungkus "docker compose exec -T <svc> cmd" -> docker exec ke container milik run ini saja
cat > "$TMP/dcw" <<EOF
#!/bin/sh
[ "\$1" = exec ] && [ "\$2" = -T ] || { echo "dcw: perintah tidak didukung" >&2; exit 2; }
shift 3
[ "\$(docker inspect -f '{{index .Config.Labels "moniq.itest"}}' "$CTR" 2>/dev/null)" = "$RUN" ] \
  || { echo "dcw: target bukan milik run ini" >&2; exit 3; }
exec docker exec -i "$CTR" "\$@"
EOF
chmod 700 "$TMP/dcw"
DC="$TMP/dcw"

docker network create --label "$LBL" "$NET" >/dev/null
docker volume create --label "$LBL" "$VOL" >/dev/null
docker run -d --name "$CTR" --label "$LBL" --network "$NET" -v "$VOL":/var/lib/postgresql/data \
  -e POSTGRES_USER=moniq_migrator -e POSTGRES_PASSWORD="$PW" -e POSTGRES_DB=moniq postgres:16-alpine >/dev/null
i=0
until docker exec "$CTR" pg_isready -h 127.0.0.1 -U moniq_migrator -d moniq >/dev/null 2>&1; do
  i=$((i + 1)); [ "$i" -lt 60 ] || { echo "FAIL: postgres uji tidak siap"; exit 1; }; sleep 1
done

$DC exec -T db psql -q -U moniq_migrator -d moniq -c "CREATE TABLE _bk_probe(v int); INSERT INTO _bk_probe SELECT generate_series(1,42)"

export COMPOSE="$DC" BACKUP_DIR="$TMP" BACKUP_ENC_KEY="itest-$(date +%s)-passphrase"

out=$(ops/backup.sh)
f=$(ls "$TMP"/moniq-*.sql.gpg)
[ -n "$f" ] || { echo "FAIL: berkas backup tidak ada"; exit 1; }
[ "$(stat -c %a "$f")" = 600 ] || { echo "FAIL: izin berkas bukan 600"; exit 1; }
if grep -aq "_bk_probe\|CREATE TABLE" "$f"; then echo "FAIL: backup tidak terenkripsi"; exit 1; fi
case "$out" in *"$BACKUP_ENC_KEY"*) echo "FAIL: kunci tercetak"; exit 1;; esac

# kunci salah harus gagal
if BACKUP_ENC_KEY=salah ops/restore.sh "$f" >/dev/null 2>&1; then echo "FAIL: kunci salah diterima"; exit 1; fi

ops/restore.sh "$f" moniq_restore_itest >/dev/null
n=$($DC exec -T db psql -qtA -U moniq_migrator -d moniq_restore_itest -c "SELECT count(*) FROM _bk_probe")
[ "$n" = 42 ] || { echo "FAIL: baris hasil restore=$n"; exit 1; }
# retensi
sleep 1; BACKUP_KEEP=1 ops/backup.sh >/dev/null; sleep 1; BACKUP_KEEP=1 ops/backup.sh >/dev/null
[ "$(ls "$TMP"/moniq-*.sql.gpg | wc -l)" = 1 ] || { echo "FAIL: retensi"; exit 1; }
echo "OK: backup terenkripsi, restore ke DB sementara cocok"
