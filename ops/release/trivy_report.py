#!/usr/bin/env python3
"""Ringkas laporan JSON Trivy (tanpa --ignore-unfixed) dan putuskan gate rilis.

- CRITICAL dengan fix: blokir.
- CRITICAL tanpa fix: dicatat, blokir kecuali ada pengecualian di trivy-exceptions.txt.
- HIGH: dicatat, tidak memblokir (utang keamanan).
Markdown ke stdout; exit 1 bila gate gagal.

pakai: trivy_report.py <exceptions.txt> <nama=laporan.json> [...]
"""
import json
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


def vulns(report):
    for res in report.get("Results") or []:
        for v in res.get("Vulnerabilities") or []:
            yield v


def summarize(name, report, exceptions):
    counts = dict.fromkeys(SEVERITIES, 0)
    fixable, unfixed, excepted, high = [], [], [], []
    for v in vulns(report):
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
            high.append(row)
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
        if high:
            print(f"**HIGH dicatat ({len(high)}, tidak memblokir; utang keamanan, tinjau dampak dan mitigasi)**\n")
            for r in high[:50]:
                print(f"- {r[0]} {r[1]} {r[2]} (fix: {r[3] or 'tidak ada'})")
            if len(high) > 50:
                print(f"- ... dan {len(high) - 50} lagi (lihat artefak JSON)")
            print()
    print("**Gate: " + ("GAGAL" if failed else "lolos") + "**")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    sys.exit(main(sys.argv[1:]))
