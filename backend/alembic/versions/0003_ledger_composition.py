"""trigger komposisi, sum nol, finalisasi (TK-101)

Revision ID: 0003
Revises: 0002
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sqlmig import run_sql  # noqa: E402

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql("0003_ledger_composition.sql")


def downgrade() -> None:
    raise NotImplementedError("migrasi hanya aditif; tanpa downgrade")
