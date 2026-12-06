from pathlib import Path

import pytest
from app import create_app
from app.db import INTEGRITY_ERRORS, all_rows, one, run, transaction
from conftest import login


def test_init_seed_refuse_existing_data(app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["init-db"]).exit_code != 0
    assert runner.invoke(args=["seed-db"]).exit_code != 0
    with app.app_context():
        assert one("SELECT COUNT(*) AS n FROM item_report")["n"] == 25


def test_schema_constraints(app):
    with app.app_context():
        with pytest.raises(INTEGRITY_ERRORS):
            with transaction():
                run(
                    "INSERT INTO item_report(title,description,reportDate,userID,locationID) VALUES ('','Invalid','2026-01-01',1,1)"
                )
        with pytest.raises(INTEGRITY_ERRORS):
            with transaction():
                run(
                    "INSERT INTO claim(message,claimStatus,userID,itemID) VALUES ('Duplicate match','ACCEPTED',9,2)"
                )
        with pytest.raises(INTEGRITY_ERRORS):
            with transaction():
                run("INSERT INTO belongsTo VALUES (9999,1)")


def test_demo_reset_and_persistence(app):
    if app.config["DATABASE_MODE"] != "demo":
        assert app.test_cli_runner().invoke(args=["reset-demo", "--yes"]).exit_code != 0
        return
    with app.app_context():
        with transaction():
            run("UPDATE item_report SET title='Persisted title' WHERE itemID=1")
    restarted = create_app(dict(app.config))
    with restarted.app_context():
        assert (
            one("SELECT title FROM item_report WHERE itemID=1")["title"]
            == "Persisted title"
        )
    image = Path(app.config["UPLOAD_FOLDER"]) / "temporary.jpg"
    image.write_bytes(b"demo upload")
    result = app.test_cli_runner().invoke(args=["reset-demo", "--yes"])
    assert result.exit_code == 0, result.output
    assert not image.exists()
    with app.app_context():
        assert (
            one("SELECT title FROM item_report WHERE itemID=1")["title"]
            == "Black laptop"
        )
        assert one("SELECT COUNT(*) AS n FROM item_report")["n"] == 25


def test_uninitialized_database_and_request_limit(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test",
            "DATABASE_MODE": "demo",
            "DEMO_DATABASE": str(tmp_path / "empty.sqlite"),
            "UPLOAD_FOLDER": str(tmp_path / "uploads" / "demo"),
            "MAX_CONTENT_LENGTH": 1024,
        }
    )
    client = app.test_client()
    response = client.get("/items/")
    assert response.status_code == 503
    assert b"init-db" in response.data
    assert client.post("/auth/login", data={"payload": "x" * 2000}).status_code == 413


def test_mysql_failure_never_falls_back_to_demo(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test",
            "DATABASE_MODE": "mysql",
            "DATABASE_URL": "",
            "UPLOAD_FOLDER": str(tmp_path / "uploads" / "mysql"),
        }
    )
    response = app.test_client().get("/items/")
    assert response.status_code == 503
    assert b"Demo mode" not in response.data
