import subprocess
import sys

from argon2 import PasswordHasher


def run(stdin: str):
    return subprocess.run([sys.executable, "-m", "app.hashpw"], input=stdin, capture_output=True, text=True)


def test_hash_verifies():
    r = run("correct horse battery\n")
    assert r.returncode == 0
    assert PasswordHasher().verify(r.stdout.strip(), "correct horse battery")


def test_short_password_rejected():
    r = run("short\n")
    assert r.returncode == 1 and r.stdout == ""
