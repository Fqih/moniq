"""Cetak hash argon2 dari password di stdin. Dipakai install.sh dan setup lokal."""
import sys

from argon2 import PasswordHasher


def main() -> int:
    password = sys.stdin.readline().rstrip("\n")
    if len(password) < 8:
        print("password minimal 8 karakter", file=sys.stderr)
        return 1
    print(PasswordHasher().hash(password))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
