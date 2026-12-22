#!/usr/bin/env python3
"""Ringkas laporan JSON Trivy (tanpa --ignore-unfixed) dan putuskan gate rilis.

- CRITICAL dengan fix: blokir.
- CRITICAL tanpa fix: dicatat, blokir kecuali ada pengecualian di trivy-exceptions.txt.
- HIGH dipisah: "runtime" (paket pip/node dan paket OS yang memproses request) vs "OS lainnya".
  Keduanya dicatat, tidak memblokir (utang keamanan).
Markdown ke stdout; exit 1 bila gate gagal.

pakai: trivy_report.py <exceptions.txt> <nama=laporan.json> [...]
"""
import json
import re
import sys

SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN")


def load_exceptions(path):
    out = {}
    for raw in open(path, encoding="utf-8"):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 2)
        if len(parts) < 3:
            raise SystemExit(f"pengecualian tanpa alasan: {line!r}")
        out[(parts[0], parts[1])] = parts[2]
    return out


# paket OS yang ikut memproses request (TLS, libc, kompresi, parser) pada image aplikasi
RUNTIME_OS = re.compile(r"^(libssl|openssl|libc6|libc-bin|musl|libc-utils|zlib|libz|libexpat|libffi|libzstd|libbz2|liblzma|libstdc\+\+|libgcc|libatomic|ca-certificates)")


def vulns(report):
    for res in report.get("Results") or []:
        lang = res.get("Class") == "lang-pkgs"
        for v in res.get("Vulnerabilities") or []:
            yield v, lang


def is_runtime(v, lang):
    return lang or bool(RUNTIME_OS.match(v.get("PkgName", "")))


def summarize(name, report, exceptions):
    counts = dict.fromkeys(SEVERITIES, 0)
    fixable, unfixed, excepted, high = [], [], [], []
    for v, lang in vulns(report):
        sev = v.get("Severity", "UNKNOWN")
        counts[sev] = counts.get(sev, 0) + 1
        row = (v["VulnerabilityID"], v.get("PkgName", "?"), v.get("InstalledVersion", "?"), v.get("FixedVersion", ""))
        if sev == "CRITICAL":
            if row[3]:
                fixable.append(row)
            else:
                reason = exceptions.get((row[0], name)) or exceptions.get((row[0], "*"))
                (excepted if reason else unfixed).append(row + (reason,))
        elif sev == "HIGH":
            high.append(row + (is_runtime(v, lang), (v.get("Title") or "")[:90]))
    return counts, fixable, unfixed, excepted, high


def main(argv):
    exceptions = load_exceptions(argv[0])
    failed = False
    print("## Hasil scan Trivy\n")
    for arg in argv[1:]:
        name, _, path = arg.partition("=")
        with open(path, encoding="utf-8") as f:
            counts, fixable, unfixed, excepted, high = summarize(name, json.load(f), exceptions)
        print(f"### {name}\n")
        print("| " + " | ".join(SEVERITIES) + " |")
        print("|" + "---|" * len(SEVERITIES))
        print("| " + " | ".join(str(counts[s]) for s in SEVERITIES) + " |\n")
        for title, rows in (("CRITICAL dengan fix (MEMBLOKIR)", fixable), ("CRITICAL tanpa fix (MEMBLOKIR, tanpa pengecualian)", unfixed)):
            if rows:
                failed = True
                print(f"**{title}**\n")
                for r in rows:
                    print(f"- {r[0]} {r[1]} {r[2]} (fix: {r[3] or 'tidak ada'})")
                print()
        if excepted:
            print("**CRITICAL tanpa fix, dikecualikan (terdokumentasi)**\n")
            for r in excepted:
                print(f"- {r[0]} {r[1]} {r[2]}: {r[4]}")
            print()
        for label, want in (("HIGH runtime (pip/node dan paket OS pemroses request)", True), ("HIGH OS lainnya", False)):
            rows = [r for r in high if r[4] is want]
            if not rows:
                continue
            print(f"**{label}: {len(rows)} (dicatat, tidak memblokir; utang keamanan, tinjau dampak dan mitigasi)**\n")
            for r in rows[:50] if not want else rows:
                print(f"- {r[0]} {r[1]} {r[2]} (fix: {r[3] or 'tidak ada'}): {r[5]}")
            if not want and len(rows) > 50:
                print(f"- ... dan {len(rows) - 50} lagi (lihat artefak JSON)")
            print()
    print("**Gate: " + ("GAGAL" if failed else "lolos") + "**")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    sys.exit(main(sys.argv[1:]))
