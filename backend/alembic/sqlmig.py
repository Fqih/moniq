from pathlib import Path

from alembic import op

SQL_DIR = Path(__file__).parent / "sql"


def run_sql(name: str) -> None:
    """Jalankan berkas SQL mentah sebagai satu skrip (tanpa parameter)."""
    # cursor DBAPI langsung: tanpa interpolasi parameter, jadi %ROWTYPE dan sejenisnya aman
    cur = op.get_bind().connection.cursor()
    cur.execute((SQL_DIR / name).read_text(encoding="utf-8"))
