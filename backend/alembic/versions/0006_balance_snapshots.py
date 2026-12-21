"""balance_snapshots (TK-108)

Revision ID: 0006
Revises: 0005
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sqlmig import run_sql  # noqa: E402

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql("0006_balance_snapshots.sql")


def downgrade() -> None:
    raise NotImplementedError("migrasi hanya aditif; tanpa downgrade")
