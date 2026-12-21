"""merchant_alias (TK-304)

Revision ID: 0007
Revises: 0006
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sqlmig import run_sql  # noqa: E402

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql("0007_merchant_alias.sql")


def downgrade() -> None:
    raise NotImplementedError("migrasi hanya aditif; tanpa downgrade")
