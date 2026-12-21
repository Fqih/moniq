"""append-only, tanpa DELETE transaksi, kolom terkunci (TK-102a)

Revision ID: 0004
Revises: 0003
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sqlmig import run_sql  # noqa: E402

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql("0004_ledger_immutability.sql")


def downgrade() -> None:
    raise NotImplementedError("migrasi hanya aditif; tanpa downgrade")
