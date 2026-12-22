#!/bin/sh
# Cek apakah tag image sudah ada di GHCR (butuh kredensial; paket yang belum ada tidak bisa dibedakan
# dari akses ditolak tanpa autentikasi).
#   GHCR_USER, GHCR_TOKEN: kredensial (token dibaca lewat stdin curl, tidak lewat argv)
#   check_tag.sh <nama-paket> <tag>   mis. fqih/moniq-api v0.1.0-alpha.1
# Exit: 0 = belum ada (404 MANIFEST_UNKNOWN), 10 = sudah ada (200), 2 = tidak jelas (gagal tertutup).
set -eu
NAME="${1:?nama paket}"; TAG="${2:?tag}"
: "${GHCR_USER:?}" "${GHCR_TOKEN:?}"
tok=$(printf 'user = "%s:%s"\n' "$GHCR_USER" "$GHCR_TOKEN" \
  | curl -sf -K - "https://ghcr.io/token?service=ghcr.io&scope=repository:$NAME:pull" \
  | python3 -c 'import sys,json; print(json.load(sys.stdin)["token"])') || { echo "gagal ambil token GHCR" >&2; exit 2; }
code=$(printf 'header = "Authorization: Bearer %s"\n' "$tok" \
  | curl -s -o /dev/null -w '%{http_code}' -K - \
      -H 'Accept: application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json' \
      "https://ghcr.io/v2/$NAME/manifests/$TAG")
case "$code" in
  404) echo "$NAME:$TAG belum ada"; exit 0;;
  200) echo "$NAME:$TAG SUDAH ADA" >&2; exit 10;;
  *) echo "$NAME:$TAG: status tidak terduga $code" >&2; exit 2;;
esac
