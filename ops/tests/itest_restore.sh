#!/bin/sh
# Tes #13 (TK-309b): backup -> restore ke DB sementara dengan salinan kunci terpisah (S-05).
# Memeriksa: trigger ikut pulih dan aktif, SUM(postings) per transaksi = 0, jumlah baris sama.
# Terisolasi: container Postgres, volume, jaringan, dan image milik run ini (nama unik, kredensial
# sintetis). Tidak membaca .env atau DATABASE_URL aplikasi dan tidak menyentuh stack dev.
# raw_events belum ada, jadi dekripsi payload dilewati.
set -eu
cd "$(dirname "$0")/../.."
ROOT=$(pwd)
unset DATABASE_URL MIGRATION_DATABASE_URL COMPOSE COMPOSE_PROJECT_NAME DB_SERVICE

RUN="itest-restore-$$-$(date +%s)"
CTR="moniq-$RUN-db"; NET="moniq-$RUN-net"; VOL="moniq-$RUN-data"; IMG="moniq-$RUN-api:run"
PW=$(od -An -N12 -tx1 /dev/urandom | tr -d ' \n'); APW=$(od -An -N12 -tx1 /dev/urandom | tr -d ' \n')
TMP=$(mktemp -d)
LBL="moniq.itest=$RUN"

# hanya resource buatan run ini; nama unik, tidak boleh sudah ada
for n in "$CTR"; do docker inspect "$n" >/dev/null 2>&1 && { echo "FAIL: $n sudah ada"; exit 1; }; done
CREATED=""
cleanup() {
  set +e
  docker rm -f -v "$CTR" >/dev/null 2>&1
  docker volume rm "$VOL" >/dev/null 2>&1
  docker network rm "$NET" >/dev/null 2>&1
  docker rmi "$IMG" >/dev/null 2>&1
  rm -rf "$TMP"
}
trap cleanup EXIT
trap 'exit 1' INT TERM
fail() { echo "FAIL: $*"; exit 1; }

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
  -v "$ROOT/ops/db/init-roles.sh":/docker-entrypoint-initdb.d/10-init-roles.sh:ro \
  -e POSTGRES_USER=moniq_migrator -e POSTGRES_PASSWORD="$PW" -e POSTGRES_DB=moniq -e APP_DB_PASSWORD="$APW" \
  postgres:16-alpine >/dev/null
i=0
until docker exec "$CTR" pg_isready -h 127.0.0.1 -U moniq_migrator -d moniq >/dev/null 2>&1; do
  i=$((i + 1)); [ "$i" -lt 60 ] || fail "postgres uji tidak siap"; sleep 1
done

docker build -q -t "$IMG" backend >/dev/null
docker run --rm --network "$NET" -e MIGRATION_DATABASE_URL="postgresql+psycopg://moniq_migrator:$PW@$CTR:5432/moniq" \
  "$IMG" alembic upgrade head >/dev/null

PSQL="$DC exec -T db psql -qtA -U moniq_migrator"

# data sintetis lewat LedgerService (kunci produksi != salinan kunci)
docker run -i --rm --network "$NET" -e DATABASE_URL="postgresql+psycopg://moniq_app:$APW@$CTR:5432/moniq" "$IMG" python - <<'PY'
import os
from sqlalchemy import create_engine
from app.services import ledger
e = create_engine(os.environ["DATABASE_URL"])
with e.begin() as c:
    ledger.create_expense(c, amount=1234, account_id=1, merchant="Uji Restore")
PY

KEY_PROD="kunci-produksi-$(date +%s)"
export BACKUP_DIR="$TMP" BACKUP_ENC_KEY="$KEY_PROD" COMPOSE="$DC"
ops/backup.sh >/dev/null
f=$(ls "$TMP"/moniq-*.sql.gpg)

# salinan kunci terpisah, disimpan di berkas sendiri (bukan env produksi)
printf '%s' "$KEY_PROD" > "$TMP/key.copy"; chmod 600 "$TMP/key.copy"
unset BACKUP_ENC_KEY
BACKUP_ENC_KEY_FILE="$TMP/key.copy" ops/restore.sh "$f" moniq_restore_t13 >/dev/null

q() { $PSQL -d "$1" -c "$2"; }
for t in transactions postings accounts categories sessions; do
  [ "$(q moniq "select count(*) from $t")" = "$(q moniq_restore_t13 "select count(*) from $t")" ] || fail "jumlah baris $t beda"
done
[ "$(q moniq "select count(*) from pg_trigger where not tgisinternal")" = "$(q moniq_restore_t13 "select count(*) from pg_trigger where not tgisinternal")" ] || fail "trigger tidak pulih"
[ "$(q moniq_restore_t13 "select count(*) from (select txn_id from postings group by txn_id having sum(amount)<>0) x")" = 0 ] || fail "ada transaksi sum<>0"
[ "$(q moniq_restore_t13 "select count(*) from transactions where status='confirmed'")" -ge 1 ] || fail "tidak ada transaksi uji"
# trigger masih menolak transaksi tidak seimbang di DB hasil restore
if $PSQL -d moniq_restore_t13 -c "insert into transactions(occurred_at,kind,amount,account_id,status,origin,finalized_at) values (now(),'expense',5,1,'confirmed','manual',now())" >/dev/null 2>&1; then
  fail "trigger tidak aktif setelah restore"
fi
echo "OK: restore dengan salinan kunci, trigger aktif, sum postings = 0, jumlah baris cocok (payload: dilewati, raw_events belum ada)"
