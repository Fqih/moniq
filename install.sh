#!/usr/bin/env bash
# Moniq installer (Ubuntu/Debian + Docker Compose). Subperintah: install | upgrade | backup | restore.
#
# Prinsip: idempoten; tidak pernah menimpa .env atau volume; tidak mencetak secret; secret dibuat di mesin
# ini; image rilis bertag tetap (tanpa build); tidak mengurus domain/sertifikat (APP_ORIGIN saja);
# tidak menjalankan reverse proxy/HTTPS (lihat docs/DEPLOY.md).
#
# Variabel:
#   MONIQ_REGISTRY   awalan registry image (wajib saat install pertama), mis. registry.example.com/moniq
#   MONIQ_VERSION    tag tetap (wajib install pertama dan upgrade); "latest" ditolak
#   APP_ORIGIN       origin publik (wajib install pertama), mis. https://moniq.example.com
#   MONIQ_DIR        direktori instalasi (default /opt/moniq)
#   PROXY_PORT       port loopback (default 8080)
#   MONIQ_PASSWORD_FILE  baca password login dari berkas (selain itu diminta interaktif tanpa echo)
#   MONIQ_NO_PULL=1  lewati docker pull (image lokal, untuk uji)
#   MONIQ_SKIP_OS_CHECK=1  lewati cek Ubuntu/Debian (untuk uji)
set -euo pipefail
umask 077

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIR="${MONIQ_DIR:-/opt/moniq}"
say() { printf '%s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

dc() { docker compose -f "$DIR/docker-compose.yml" --env-file "$DIR/.env" --env-file "$DIR/release.env" "$@"; }

check_host() {
  if [ "${MONIQ_SKIP_OS_CHECK:-}" != 1 ]; then
    [ -r /etc/os-release ] || die "tidak bisa membaca /etc/os-release"
    # shellcheck disable=SC1091
    . /etc/os-release
    case " ${ID:-} ${ID_LIKE:-} " in *" debian "*|*" ubuntu "*) ;; *) die "hanya Ubuntu/Debian yang didukung (set MONIQ_SKIP_OS_CHECK=1 untuk uji)";; esac
  fi
  command -v docker >/dev/null || die "docker tidak ditemukan"
  docker compose version >/dev/null 2>&1 || die "plugin 'docker compose' tidak ditemukan"
  command -v openssl >/dev/null || die "openssl tidak ditemukan"
  command -v gpg >/dev/null || die "gpg tidak ditemukan (dibutuhkan untuk backup terenkripsi)"
}

valid_version() { [[ "$1" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] && [ "$1" != latest ]; }

write_release_env() {
  local reg="$1" ver="$2" port="$3"
  # berkas ini dikelola skrip (boleh ditulis ulang); rahasia ada di .env
  {
    printf 'MONIQ_REGISTRY=%s\n' "$reg"
    printf 'MONIQ_VERSION=%s\n' "$ver"
    printf 'PROXY_PORT=%s\n' "$port"
    printf 'COMPOSE_PROJECT_NAME=%s\n' "${COMPOSE_PROJECT_NAME:-moniq}"
  } > "$DIR/release.env"
}

read_release_var() { sed -n "s/^$1=//p" "$DIR/release.env" | head -n1; }

copy_assets() {
  install -m 0644 "$SRC/ops/release/docker-compose.yml" "$DIR/docker-compose.yml"
  install -m 0644 "$SRC/ops/proxy/nginx.conf" "$DIR/nginx.conf"
  install -m 0755 "$SRC/ops/db/init-roles.sh" "$DIR/init-roles.sh"
  install -m 0755 "$SRC/ops/backup.sh" "$DIR/backup.sh"
  install -m 0755 "$SRC/ops/restore.sh" "$DIR/restore.sh"
}

make_env() {
  local origin="$1" image="$2" pw hash
  if [ -n "${MONIQ_PASSWORD_FILE:-}" ]; then
    [ -r "$MONIQ_PASSWORD_FILE" ] || die "MONIQ_PASSWORD_FILE tidak terbaca"
    pw=$(head -n1 "$MONIQ_PASSWORD_FILE")
  else
    [ -t 0 ] || die "tidak ada terminal: pakai MONIQ_PASSWORD_FILE"
    read -r -s -p "Password login Moniq (min 8 karakter): " pw; echo
  fi
  # hash dihitung di container image rilis; password lewat stdin, bukan argumen
  hash=$(printf '%s\n' "$pw" | docker run --rm -i "$image" python -m app.hashpw) || die "gagal membuat hash password"
  unset pw
  local env_name=prod
  case "$origin" in https://*) ;; *) env_name=dev;; esac
  {
    printf 'MIGRATOR_DB_PASSWORD=%s\n' "$(openssl rand -hex 24)"
    printf 'APP_DB_PASSWORD=%s\n' "$(openssl rand -hex 24)"
    printf 'SESSION_SECRET=%s\n' "$(openssl rand -hex 32)"
    printf "AUTH_PASSWORD_HASH='%s'\n" "$hash"
    printf 'APP_ORIGIN=%s\n' "$origin"
    printf 'APP_ENV=%s\n' "$env_name"
    printf 'TRUSTED_PROXY_HEADERS=\n'
  } > "$DIR/.env.new"
  chmod 600 "$DIR/.env.new"
  mv "$DIR/.env.new" "$DIR/.env"
}

wait_api() {
  local i
  for i in $(seq 1 60); do
    if dc exec -T api python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=2)" >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  die "api tidak sehat setelah 120 detik (lihat: docker compose logs api)"
}

cmd_install() {
  check_host
  mkdir -p "$DIR"
  local first=0
  [ -f "$DIR/release.env" ] || first=1
  local reg ver port
  if [ "$first" = 1 ]; then
    reg="${MONIQ_REGISTRY:-}"; ver="${MONIQ_VERSION:-}"
    [ -n "$reg" ] || die "MONIQ_REGISTRY wajib saat install pertama"
    [ -n "$ver" ] || die "MONIQ_VERSION wajib saat install pertama"
  else
    reg="${MONIQ_REGISTRY:-$(read_release_var MONIQ_REGISTRY)}"; ver="${MONIQ_VERSION:-$(read_release_var MONIQ_VERSION)}"
  fi
  valid_version "$ver" || die "MONIQ_VERSION harus tag tetap (bukan 'latest')"
  port="${PROXY_PORT:-$( [ "$first" = 1 ] && echo 8080 || read_release_var PROXY_PORT )}"
  copy_assets
  write_release_env "$reg" "$ver" "$port"

  if [ -f "$DIR/.env" ]; then
    say "mempertahankan .env yang ada (tidak ditimpa)"
  else
    local origin="${APP_ORIGIN:-}"
    [ -n "$origin" ] || die "APP_ORIGIN wajib saat .env belum ada (mis. https://moniq.example.com)"
    case "$origin" in https://*|http://localhost*|http://127.0.0.1*) ;; *) die "APP_ORIGIN harus https:// (http hanya untuk localhost)";; esac
    [ "${MONIQ_NO_PULL:-}" = 1 ] || docker pull "$reg/moniq-api:$ver" >/dev/null
    make_env "${origin%/}" "$reg/moniq-api:$ver"
    say ".env dibuat (izin 600). Secret tidak ditampilkan."
  fi
  if [ ! -f "$DIR/backup.key" ]; then
    openssl rand -hex 32 > "$DIR/backup.key"
    say "kunci backup dibuat: $DIR/backup.key (salin ke tempat aman TERPISAH dari server; tidak ditampilkan)"
  fi

  [ "${MONIQ_NO_PULL:-}" = 1 ] || dc pull
  dc up -d
  wait_api
  say "Moniq berjalan di http://127.0.0.1:$port (hanya loopback)."
  say "HTTPS: pasang reverse proxy milik Anda; lihat docs/DEPLOY.md. Skrip ini tidak mengurus domain/sertifikat."
}

cmd_backup() {
  [ -f "$DIR/release.env" ] || die "belum terpasang di $DIR"
  COMPOSE="docker compose -f $DIR/docker-compose.yml --env-file $DIR/.env --env-file $DIR/release.env" \
  BACKUP_ENC_KEY_FILE="$DIR/backup.key" BACKUP_DIR="$DIR/backups" "$DIR/backup.sh"
}

cmd_upgrade() {
  check_host
  [ -f "$DIR/release.env" ] || die "belum terpasang di $DIR; jalankan install"
  local ver="${MONIQ_VERSION:-}" reg port
  [ -n "$ver" ] || die "MONIQ_VERSION (tag baru) wajib"
  valid_version "$ver" || die "MONIQ_VERSION harus tag tetap (bukan 'latest')"
  reg="${MONIQ_REGISTRY:-$(read_release_var MONIQ_REGISTRY)}"; port="$(read_release_var PROXY_PORT)"
  say "backup sebelum upgrade..."
  cmd_backup
  copy_assets
  write_release_env "$reg" "$ver" "$port"
  [ "${MONIQ_NO_PULL:-}" = 1 ] || dc pull
  dc up -d
  wait_api
  say "upgrade ke $ver selesai. Rollback: lihat README (Operasional), jangan turunkan versi tanpa uji."
}

cmd_restore() {
  [ -f "$DIR/release.env" ] || die "belum terpasang di $DIR"
  local file="${1:-}" target="${2:-moniq_restore_tmp}"
  [ -n "$file" ] || die "pakai: install.sh restore <berkas.sql.gpg> [nama_db_sementara]"
  COMPOSE="docker compose -f $DIR/docker-compose.yml --env-file $DIR/.env --env-file $DIR/release.env" \
  BACKUP_ENC_KEY_FILE="$DIR/backup.key" "$DIR/restore.sh" "$file" "$target"
}

case "${1:-}" in
  install) cmd_install ;;
  upgrade) cmd_upgrade ;;
  backup) cmd_backup ;;
  restore) shift; cmd_restore "$@" ;;
  *) sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'; [ -z "${1:-}" ] || exit 2 ;;
esac
