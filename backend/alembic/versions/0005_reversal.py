"""constraint reversal (TK-102b)

Revision ID: 0005
Revises: 0004
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sqlmig import run_sql  # noqa: E402

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql("0005_reversal.sql")


def downgrade() -> None:
    raise NotImplementedError("migrasi hanya aditif; tanpa downgrade")
