import os
import uuid
from dataclasses import dataclass
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url

REQUIRED = {
    "DATABASE_URL": "postgresql+psycopg://u:p@localhost/db",
    "SESSION_SECRET": "x" * 32,
    "AUTH_PASSWORD_HASH": "hash",
    "APP_ORIGIN": "https://moniq.example.com",
}
BACKEND = Path(__file__).resolve().parent.parent


@pytest.fixture
def valid_env():
    return dict(REQUIRED)


def _admin_url():
    url = os.environ.get("MIGRATION_DATABASE_URL")
    if not url:
        pytest.skip("MIGRATION_DATABASE_URL tidak di-set (butuh PostgreSQL asli)")
    return make_url(url)


def _drop(admin: Engine, name: str) -> None:
    with admin.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
        c.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))


def _migrate(url) -> None:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url.render_as_string(hide_password=False).replace("%", "%%"))
    command.upgrade(cfg, "head")


@pytest.fixture(scope="session")
def template_db():
    admin_url = _admin_url()
    admin = create_engine(admin_url.set(database="postgres"))
    name = f"moniq_tpl_{uuid.uuid4().hex[:8]}"
    with admin.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
        c.execute(text(f'CREATE DATABASE "{name}"'))
    try:
        _migrate(admin_url.set(database=name))
        yield name
    finally:
        _drop(admin, name)
        admin.dispose()


@dataclass
class Db:
    name: str
    migrator: Engine  # role migrasi (superuser, hanya untuk arrange/inspeksi)
    app: Engine  # role aplikasi (hak terbatas)


@pytest.fixture
def db(template_db):
    admin_url = _admin_url()
    app_pw = os.environ.get("APP_DB_PASSWORD")
    admin = create_engine(admin_url.set(database="postgres"))
    name = f"moniq_t_{uuid.uuid4().hex[:10]}"
    with admin.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
        c.execute(text(f'CREATE DATABASE "{name}" TEMPLATE "{template_db}"'))
    migrator = create_engine(admin_url.set(database=name))
    app_url = admin_url.set(database=name, username="moniq_app", password=app_pw)
    app = create_engine(app_url, hide_parameters=True)
    try:
        yield Db(name, migrator, app)
    finally:
        migrator.dispose()
        app.dispose()
        _drop(admin, name)
        admin.dispose()


PASSWORD = "sandi-uji-sintetis"


@pytest.fixture
def api(db):
    """Aplikasi memakai DB klon, role aplikasi, HTTPS (cookie Secure ikut terkirim)."""
    from argon2 import PasswordHasher
    from fastapi.testclient import TestClient

    from app.config import load_settings
    from app.main import create_app

    settings = load_settings({
        **REQUIRED,
        "DATABASE_URL": db.app.url.render_as_string(hide_password=False),
        "AUTH_PASSWORD_HASH": PasswordHasher().hash(PASSWORD),
    })
    app = create_app(settings, engine=db.app)
    client = TestClient(app, base_url="https://testserver", headers={"Origin": settings.app_origin})
    client.app_ref = app
    return client


@pytest.fixture
def authed(api):
    r = api.post("/api/v1/auth/login", json={"password": PASSWORD})
    assert r.status_code == 200
    return api
