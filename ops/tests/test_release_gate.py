"""Tes fixture untuk audit_layers.py dan trivy_report.py (stdlib saja, tanpa docker/trivy).

jalankan: python3 -m unittest ops/tests/test_release_gate.py
Semua isi sintetis.
"""
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest

# dipecah agar pemindai rahasia tidak menandai fixture sintetis ini
HDR = "-----BEGIN " + "PRIVATE KEY-----"
ROOT = os.path.join(os.path.dirname(__file__), "..", "release")


def layer_tar(files):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for name, data in files.items():
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            t.addfile(ti, io.BytesIO(data))
    return buf.getvalue()


def docker_archive(path, layers, env=None, labels=None):
    with tarfile.open(path, "w") as t:
        def add(name, data):
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            t.addfile(ti, io.BytesIO(data))
        names = []
        for i, files in enumerate(layers):
            n = f"l{i}/layer.tar"
            add(n, layer_tar(files))
            names.append(n)
        add("config.json", json.dumps({"config": {"Env": env or [], "Labels": labels or {}}, "history": []}).encode())
        add("manifest.json", json.dumps([{"Config": "config.json", "Layers": names}]).encode())


def oci_archive(path, layers):
    with tarfile.open(path, "w") as t:
        def add(name, data):
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            t.addfile(ti, io.BytesIO(data))
        def put(data):
            d = hashlib.sha256(data).hexdigest()
            add(f"blobs/sha256/{d}", data)
            return "sha256:" + d
        ld = [{"digest": put(layer_tar(f))} for f in layers]
        cfg = put(json.dumps({"config": {}, "history": []}).encode())
        man = put(json.dumps({"config": {"digest": cfg}, "layers": ld}).encode())
        add("index.json", json.dumps({"manifests": [{"digest": man}]}).encode())


def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(ROOT, script), *args], capture_output=True, text=True)


class AuditLayers(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def test_clean_image_passes(self):
        p = os.path.join(self.d, "a.tar")
        docker_archive(p, [{"app/main.py": b"print(1)\n", ".env.example": b"X=\n"}])
        r = run("audit_layers.py", p)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_secret_deleted_in_later_layer_still_found(self):
        p = os.path.join(self.d, "b.tar")
        docker_archive(p, [{"app/.env": b"A=b\n", "k/backup.key": b"x"}, {"app/ok": b"1"}])
        r = run("audit_layers.py", p)
        self.assertEqual(r.returncode, 1)
        self.assertIn("layer 0", r.stdout)
        self.assertIn("backup.key", r.stdout)

    def test_oci_private_key_and_value_not_printed(self):
        p = os.path.join(self.d, "c.tar")
        marker = HDR.encode() + b"\nSECRETVALUE123" + b"A" * 80 + b"\n"
        oci_archive(p, [{"srv/x.pem": marker}])
        r = run("audit_layers.py", p)
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("SECRETVALUE123", r.stdout + r.stderr)

    def test_docs_placeholder_key_is_not_a_finding(self):
        p = os.path.join(self.d, "e.tar")
        docker_archive(p, [{"npm/config.md": ('key="' + HDR + '\\nXXXX\\n-----END ' + 'PRIVATE KEY-----"\n').encode(), ".npmrc": b""}])
        self.assertEqual(run("audit_layers.py", p).returncode, 0)

    def test_npmrc_with_token_is_a_finding(self):
        p = os.path.join(self.d, "f.tar")
        docker_archive(p, [{"home/.npmrc": b"//registry.npmjs.org/:_authToken=abc123\n"}])
        r = run("audit_layers.py", p)
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("abc123", r.stdout)

    def test_required_label_checked_in_image_config(self):
        src = "org.opencontainers.image.source=https://example.invalid/r"
        ok, bad = os.path.join(self.d, "g.tar"), os.path.join(self.d, "h.tar")
        docker_archive(ok, [{"a": b"1"}], labels={"org.opencontainers.image.source": "https://example.invalid/r"})
        docker_archive(bad, [{"a": b"1"}])
        self.assertEqual(run("audit_layers.py", "--require-label", src, ok).returncode, 0)
        r = run("audit_layers.py", "--require-label", src, bad)
        self.assertEqual(r.returncode, 1)
        self.assertIn("label", r.stdout)

    def test_env_secret_in_config(self):
        p = os.path.join(self.d, "d.tar")
        docker_archive(p, [{"a": b"1"}], env=["DB_PASSWORD=hunter2"])
        r = run("audit_layers.py", p)
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("hunter2", r.stdout)


def report(vulns, cls="os-pkgs"):
    return {"Results": [{"Class": cls, "Vulnerabilities": vulns}]}


def vuln(id_, sev, fixed=""):
    return {"VulnerabilityID": id_, "PkgName": "pkg", "InstalledVersion": "1", "FixedVersion": fixed, "Severity": sev}


class TrivyReport(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.exc = os.path.join(self.d, "exc.txt")
        open(self.exc, "w").write("# kosong\n")

    def go(self, vulns):
        p = os.path.join(self.d, "r.json")
        json.dump(report(vulns), open(p, "w"))
        return run("trivy_report.py", self.exc, f"moniq-api={p}")

    def test_fixable_critical_blocks(self):
        self.assertEqual(self.go([vuln("CVE-1", "CRITICAL", "2")]).returncode, 1)

    def test_unfixed_critical_blocks_and_is_reported(self):
        r = self.go([vuln("CVE-2", "CRITICAL")])
        self.assertEqual(r.returncode, 1)
        self.assertIn("CVE-2", r.stdout)

    def test_unfixed_critical_with_documented_exception(self):
        open(self.exc, "a").write("CVE-2 moniq-api tidak terjangkau; mitigasi: bind loopback\n")
        r = self.go([vuln("CVE-2", "CRITICAL")])
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("dikecualikan", r.stdout)

    def test_high_logged_not_blocking(self):
        r = self.go([vuln("CVE-3", "HIGH", "2"), vuln("CVE-4", "HIGH")])
        self.assertEqual(r.returncode, 0)
        self.assertIn("CVE-3", r.stdout)

    def test_high_split_runtime_vs_other(self):
        p = os.path.join(self.d, "r.json")
        json.dump({"Results": [
            {"Class": "lang-pkgs", "Vulnerabilities": [vuln("CVE-10", "HIGH", "2")]},
            {"Class": "os-pkgs", "Vulnerabilities": [
                dict(vuln("CVE-11", "HIGH"), PkgName="libssl3t64"), dict(vuln("CVE-12", "HIGH"), PkgName="login")]},
        ]}, open(p, "w"))
        out = run("trivy_report.py", self.exc, f"moniq-api={p}").stdout
        rt, other = out.split("HIGH OS lainnya")
        self.assertIn("CVE-10", rt)
        self.assertIn("CVE-11", rt)
        self.assertNotIn("CVE-12", rt)
        self.assertIn("CVE-12", other)

    def test_exception_without_reason_rejected(self):
        open(self.exc, "a").write("CVE-2 moniq-api\n")
        self.assertNotEqual(self.go([vuln("CVE-9", "LOW")]).returncode, 0)


if __name__ == "__main__":
    unittest.main()
