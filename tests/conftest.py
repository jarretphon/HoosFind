"""Shared behavior suite; optionally runs against a dedicated empty MySQL schema."""
import os
from urllib.parse import urlsplit

import pytest

from app import create_app
from app.db import initialize, run, tables
from app.seed import seed


@pytest.fixture
def app(tmp_path):
    mysql_url = os.getenv("HOOSFIND_TEST_MYSQL_URL", "")
    if mysql_url and not urlsplit(mysql_url).path.lstrip("/").startswith("hoosfind_test_"):
        pytest.fail("MySQL tests require a dedicated database named hoosfind_test_...")
    config = {"TESTING":True,"SECRET_KEY":"test-secret", "DATABASE_MODE":"mysql" if mysql_url else "demo",
              "DATABASE_URL":mysql_url,"DEMO_DATABASE":str(tmp_path/"test.sqlite"),
              "UPLOAD_FOLDER":str(tmp_path/"uploads"/("mysql" if mysql_url else "demo"))}
    application = create_app(config)
    with application.app_context():
        if tables():
            pytest.fail("Refusing to run MySQL tests against a nonempty database")
        initialize()
        seed()
    yield application
    if mysql_url:
        with application.app_context():
            run("DROP PROCEDURE IF EXISTS decide_claim")
            for table in ("claim","belongsTo","images","item_report","building","outdoors","user_phone","location","category","user_account"):
                run("DROP TABLE "+table)


@pytest.fixture
def client(app):
    return app.test_client()


def post(client,url,data=None,**kwargs):
    with client.session_transaction() as session:
        token = session.get("csrf_token")
    if not token:
        client.get("/auth/", follow_redirects=True)
        with client.session_transaction() as session:
            token = session["csrf_token"]
    payload = dict(data or {})
    payload["csrf_token"] = token
    return client.post(url,data=payload,**kwargs)


def login(client,email="alex@virginia.edu"):
    return post(client,"/auth/login",{"email":email,"password":"HoosFind2026!"})
