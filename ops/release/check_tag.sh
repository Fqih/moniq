#!/bin/sh
# Pastikan tag image belum ada di GHCR. Dua pemeriksaan independen, keduanya harus bilang "belum ada":
#   1. gh api (daftar versi paket): 200 + tag ada = gagal; 404 "belum ada"; 401/403/lainnya = gagal tertutup.
#   2. manifest registry terautentikasi: 404 MANIFEST_UNKNOWN = belum ada; 200 = gagal; lainnya = gagal.
#   check_tag.sh <pemilik> <paket> <tag>      mis. Fqih moniq-api v0.1.0-alpha.1
#   env: GH_TOKEN (gh api) dan GHCR_USER + GHCR_TOKEN (registry); token tidak lewat argv.
# Exit: 0 belum ada, 10 sudah ada, 2 tidak jelas.
set -eu
OWNER="${1:?pemilik}"; PKG="${2:?paket}"; TAG="${3:?tag}"
: "${GH_TOKEN:?}" "${GHCR_USER:?}" "${GHCR_TOKEN:?}"
LOWER=$(printf '%s' "$OWNER" | tr 'A-Z' 'a-z')

err=$(mktemp); trap 'rm -f "$err"' EXIT
if out=$(gh api --paginate "/users/$OWNER/packages/container/$PKG/versions?per_page=100" 2>"$err"); then
  if printf '%s' "$out" | jq -e --arg t "$TAG" 'any(.[]; (.metadata.container.tags // []) | index($t))' >/dev/null; then
    echo "$PKG:$TAG SUDAH ADA (gh api)" >&2; exit 10
  fi
elif grep -q 'HTTP 404' "$err"; then
  :  # paket belum ada sama sekali
else
  echo "gh api tidak jelas untuk $PKG: $(tr '\n' ' ' < "$err" | cut -c1-200)" >&2; exit 2
fi

tok=$(printf 'user = "%s:%s"\n' "$GHCR_USER" "$GHCR_TOKEN" \
  | curl -sf -K - "https://ghcr.io/token?service=ghcr.io&scope=repository:$LOWER/$PKG:pull" \
  | jq -r .token) || { echo "gagal ambil token GHCR" >&2; exit 2; }
body=$(mktemp)
code=$(printf 'header = "Authorization: Bearer %s"\n' "$tok" \
  | curl -s -o "$body" -w '%{http_code}' -K - \
      -H 'Accept: application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json' \
      "https://ghcr.io/v2/$LOWER/$PKG/manifests/$TAG")
case "$code" in
  404) grep -q MANIFEST_UNKNOWN "$body" && { rm -f "$body"; echo "$PKG:$TAG belum ada"; exit 0; }
       rm -f "$body"; echo "$PKG:$TAG: 404 tanpa MANIFEST_UNKNOWN" >&2; exit 2;;
  200) rm -f "$body"; echo "$PKG:$TAG SUDAH ADA (registry)" >&2; exit 10;;
  *) rm -f "$body"; echo "$PKG:$TAG: status registry tidak terduga $code" >&2; exit 2;;
esac
