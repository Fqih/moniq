#!/usr/bin/env bash
# Uji install.sh di host Debian terisolasi: daemon Docker sekali pakai (dind, bukan socket host) dan
# container Debian bersih yang menjalankan installer. Image aplikasi dibangun dari HEAD, di-docker-save,
# lalu dimuat ke dind; installer tidak membangun apa pun dan tidak menarik image. Data sintetis saja.
# Semua resource berlabel/bernama unik per run dan dihapus saat selesai (juga saat gagal).
set -euo pipefail
cd "$(dirname "$0")/../.."
RUN="itest-iso-$$-$(date +%s)"
DIND="moniq-$RUN-dind"; DEB="moniq-$RUN-deb"; CLI="moniq-$RUN-cli"; VOL="moniq-$RUN-opt"
REG=moniq-iso; VER="iso-$RUN"; PORT=18080
TMP=$(mktemp -d)
cleanup() {
  set +e
  docker rm -f -v "$DEB" "$CLI" "$DIND" >/dev/null 2>&1
  docker volume rm "$VOL" >/dev/null 2>&1
  docker rmi "$REG/moniq-api:$VER" "$REG/moniq-web:$VER" >/dev/null 2>&1
  rm -rf "$TMP"
}
trap cleanup EXIT
trap 'exit 1' INT TERM
fail() { echo "FAIL: $*"; exit 1; }

docker build -q -t "$REG/moniq-api:$VER" backend >/dev/null
docker build -q -t "$REG/moniq-web:$VER" frontend >/dev/null

docker volume create "$VOL" >/dev/null
docker run -d --privileged --name "$DIND" -e DOCKER_TLS_CERTDIR= -v "$VOL":/opt/moniq docker:dind >/dev/null
i=0; until docker exec "$DIND" docker info >/dev/null 2>&1; do i=$((i+1)); [ "$i" -lt 60 ] || fail "dind tidak siap"; sleep 1; done
docker save "$REG/moniq-api:$VER" "$REG/moniq-web:$VER" postgres:16-alpine nginx:1.27-alpine | docker exec -i "$DIND" docker load >/dev/null

# host Debian bersih berbagi jaringan dengan dind (127.0.0.1 = loopback daemon uji)
docker create --name "$CLI" docker:cli >/dev/null
docker cp "$CLI":/usr/local/bin/docker "$TMP/docker"
docker cp "$CLI":/usr/local/libexec/docker/cli-plugins/docker-compose "$TMP/docker-compose"
docker run -d --name "$DEB" --network "container:$DIND" -v "$VOL":/opt/moniq -e DOCKER_HOST=tcp://127.0.0.1:2375 debian:12-slim sleep infinity >/dev/null
docker cp "$TMP/docker" "$DEB":/usr/local/bin/docker
docker exec "$DEB" mkdir -p /usr/local/lib/docker/cli-plugins
docker cp "$TMP/docker-compose" "$DEB":/usr/local/lib/docker/cli-plugins/docker-compose
docker exec "$DEB" sh -c 'apt-get update -qq >/dev/null && apt-get install -y -qq --no-install-recommends bash curl gnupg openssl iproute2 ca-certificates >/dev/null'
git archive --format=tar HEAD | docker exec -i "$DEB" sh -c 'mkdir -p /src && tar -xf - -C /src'

PASS="itest-password-$RANDOM$RANDOM"
docker exec -i "$DEB" sh -c 'umask 077; cat > /root/pw' <<< "$PASS"
run() { docker exec -e MONIQ_REGISTRY="$REG" -e MONIQ_VERSION="$VER" -e MONIQ_NO_PULL=1 -e MONIQ_DIR=/opt/moniq \
  -e APP_ORIGIN="http://localhost:$PORT" -e PROXY_PORT="$PORT" -e MONIQ_PASSWORD_FILE=/root/pw "$DEB" bash /src/install.sh "$@"; }

echo "os: $(docker exec "$DEB" sh -c '. /etc/os-release; echo $PRETTY_NAME')"
run install >"$TMP/o1" 2>&1 || { sed 's/^/  /' "$TMP/o1" | tail -20; fail "install #1"; }
h1=$(docker exec "$DEB" sh -c 'sha256sum < /opt/moniq/.env | cut -c1-64')
run install >"$TMP/o2" 2>&1 || { sed 's/^/  /' "$TMP/o2" | tail -20; fail "install #2"; }
h2=$(docker exec "$DEB" sh -c 'sha256sum < /opt/moniq/.env | cut -c1-64')
echo ".env sha256 run1=$h1 run2=$h2"
[ "$h1" = "$h2" ] || fail ".env berubah di run kedua"
if grep -qF "$PASS" "$TMP/o1" "$TMP/o2"; then fail "password tercetak"; fi
if docker exec "$DEB" grep -q '^\s*build:' /opt/moniq/docker-compose.yml; then fail "compose memakai build"; fi
code=$(docker exec "$DEB" curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT/")
[ "$code" = 200 ] || fail "web http $code"
addrs=$(docker exec "$DEB" ss -ltnH "sport = :$PORT" | awk '{print $4}')
[ -n "$addrs" ] || fail "port tidak listen"
for a in $addrs; do case "$a" in 127.0.0.1:*) ;; *) fail "port di luar loopback: $a";; esac; done
echo "listen: $(echo $addrs | tr '\n' ' ')"
docker exec "$DEB" docker compose -f /opt/moniq/docker-compose.yml --env-file /opt/moniq/.env --env-file /opt/moniq/release.env down -v >/dev/null 2>&1 || true
echo "OK: Debian terisolasi, install dua kali, .env identik, loopback saja, tanpa build"
