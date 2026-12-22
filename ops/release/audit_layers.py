#!/usr/bin/env python3
"""Audit setiap layer image (bukan hanya filesystem akhir) dari arsip OCI atau docker save.

Mencari: berkas .env/backup.key/dump backup/kunci privat, direktori .git, dan variabel rahasia di config
atau riwayat build. Layer yang berkas rahasianya dihapus di layer berikutnya tetap ketahuan.
Nilai rahasia tidak pernah dicetak, hanya nama berkas/layer.

pakai: audit_layers.py [--require-label KUNCI=NILAI ...] <arsip.tar> [...]   exit 1 bila ada temuan.
--require-label: label wajib ada di config image dalam arsip (bukan hanya di Dockerfile).
Riwayat build (setara docker history) dicetak untuk ditinjau; ENV/ARG rahasia dengan nilai dihitung temuan.
"""
import gzip
import io
import json
import re
import sys
import tarfile

NAME_RULES = [
    (re.compile(r"(^|/)\.env(\.[^/]*)?$"), "berkas .env", {".env.example", ".env.sample", ".env.template"}),
    (re.compile(r"(^|/)release\.env$"), "release.env", set()),
    (re.compile(r"(^|/)backup\.key$"), "backup.key", set()),
    (re.compile(r"\.sql\.gpg$"), "backup terenkripsi", set()),
    (re.compile(r"(^|/)id_(rsa|dsa|ecdsa|ed25519)$"), "kunci SSH privat", set()),
    (re.compile(r"(^|/)\.git(/|$)"), "direktori .git", set()),
]
CONTENT_RULES = [
    # header + badan base64 sungguhan (dokumentasi berisi placeholder "XXXX" tidak ikut)
    (re.compile(rb"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----\r?\n[A-Za-z0-9+/=\r\n]{64,}"), "kunci privat"),
    (re.compile(rb"AKIA[0-9A-Z]{16}"), "pola AWS access key"),
    (re.compile(rb"gh[pousr]_[A-Za-z0-9]{36,}"), "pola token GitHub"),
]
# berkas kredensial: hanya temuan bila isinya memuat kredensial (berkas kosong/bawaan tidak)
CRED_FILE = re.compile(r"(^|/)\.(npmrc|pypirc|netrc)$|(^|/)pip\.conf$")
CRED_BODY = re.compile(rb"_authToken\s*=\s*\S+|_password\s*=\s*\S+|\bpassword\s*[=\s]\s*\S+")
SECRET_ENV = re.compile(r"(PASSWORD|PASSWD|SECRET|TOKEN|PRIVATE_KEY|API_KEY|CREDENTIAL)", re.I)
MAX_SCAN = 512 * 1024


def read_member(tar, path):
    f = tar.extractfile(path)
    if f is None:
        raise SystemExit(f"{path} tidak ada di arsip")
    return f.read()


def blob(tar, digest):
    return read_member(tar, "blobs/" + digest.replace(":", "/"))


def manifest_from_oci(tar):
    index = json.loads(read_member(tar, "index.json"))
    desc = index["manifests"][0]
    m = json.loads(blob(tar, desc["digest"]))
    if "manifests" in m:  # indeks bertingkat: ambil linux/amd64 atau yang pertama
        pick = next((x for x in m["manifests"] if x.get("platform", {}).get("architecture") == "amd64"), m["manifests"][0])
        m = json.loads(blob(tar, pick["digest"]))
    config = json.loads(blob(tar, m["config"]["digest"]))
    layers = [(l["digest"], lambda t, d=l["digest"]: blob(t, d)) for l in m["layers"]]
    return config, layers


def manifest_from_docker(tar):
    m = json.loads(read_member(tar, "manifest.json"))[0]
    config = json.loads(read_member(tar, m["Config"]))
    layers = [(p, lambda t, p=p: read_member(t, p)) for p in m["Layers"]]
    return config, layers


def open_layer(data):
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    return tarfile.open(fileobj=io.BytesIO(data))


def audit(path, labels=()):
    findings = []
    with tarfile.open(path) as tar:
        names = set(tar.getnames())
        config, layers = manifest_from_oci(tar) if "index.json" in names else manifest_from_docker(tar)
        have = config.get("config", {}).get("Labels") or {}
        for want in labels:
            key, _, val = want.partition("=")
            if have.get(key) != val:
                findings.append(f"config: label {key} tidak sesuai (ada: {have.get(key)!r})")
        for env in config.get("config", {}).get("Env") or []:
            key, _, val = env.partition("=")
            if SECRET_ENV.search(key) and val:
                findings.append(f"config: variabel ENV bernama rahasia berisi nilai ({key})")
        for i, h in enumerate(config.get("history") or []):
            cmd = h.get("created_by", "")
            shown = re.sub(r"([A-Za-z0-9_]*(?:PASSWORD|SECRET|TOKEN|API_KEY|PRIVATE_KEY)[A-Za-z0-9_]*)=\S+", r"\1=<disamarkan>", cmd, flags=re.I)
            print(f"  history[{i}]: {shown[:160]}")
            for m in re.finditer(r"\b(?:ENV|ARG)\s+([A-Za-z0-9_]*(?:PASSWORD|SECRET|TOKEN|API_KEY|PRIVATE_KEY)[A-Za-z0-9_]*)=\S+", cmd, re.I):
                findings.append(f"history[{i}]: ENV/ARG rahasia ({m.group(1)}) dengan nilai")
        for n, (digest, loader) in enumerate(layers):
            with open_layer(loader(tar)) as layer:
                for member in layer:
                    base = member.name.lstrip("./")
                    for rx, label, allow in NAME_RULES:
                        if rx.search(base) and base.rsplit("/", 1)[-1] not in allow:
                            findings.append(f"layer {n} ({digest[:19]}): {label}: {base}")
                    if member.isfile() and 0 < member.size <= MAX_SCAN:
                        data = layer.extractfile(member).read()
                        if CRED_FILE.search(base) and CRED_BODY.search(data):
                            findings.append(f"layer {n} ({digest[:19]}): kredensial di {base}")
                        for rx, label in CONTENT_RULES:
                            if rx.search(data):
                                findings.append(f"layer {n} ({digest[:19]}): {label} di {base}")
    return len(layers), findings


def main(argv):
    labels, paths = [], []
    it = iter(argv)
    for a in it:
        if a == "--require-label":
            labels.append(next(it))
        else:
            paths.append(a)
    bad = 0
    for p in paths:
        n, findings = audit(p, labels)
        print(f"{p}: {n} layer diaudit, {len(findings)} temuan")
        for f in findings:
            print("  - " + f)
        bad += len(findings)
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    sys.exit(main(sys.argv[1:]))
