import os

import pytest
from sqlalchemy import create_engine, text

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL tidak di-set")


def test_app_role_connects():
    with create_engine(URL).connect() as c:
        assert c.execute(text("select 1")).scalar() == 1
        assert c.execute(text("select current_user")).scalar() == "moniq_app"


def test_app_role_not_superuser():
    with create_engine(URL).connect() as c:
        assert c.execute(text("select rolsuper from pg_roles where rolname=current_user")).scalar() is False
