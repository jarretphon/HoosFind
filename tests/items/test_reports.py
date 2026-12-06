from datetime import date, timedelta
from io import BytesIO
from pathlib import Path

from app.db import all_rows, one, run, transaction
from conftest import login, post
from PIL import Image
from werkzeug.datastructures import MultiDict


def photo():
    image = BytesIO()
    Image.new("RGB", (40, 40), "orange").save(image, "PNG")
    image.seek(0)
    return image, "photo.png"


def form(**changes):
    values = {
        "title": "Test found camera",
        "description": "Found near a library chair.",
        "reportDate": date.today().isoformat(),
        "locationID": "5",
        "categoryIDs": ["1", "5"],
    }
    values.update(changes)
    return values


def test_create_edit_and_multiple_categories(client, app):
    login(client)
    response = post(client, "/items/new", form(photos=[photo(), photo()]))
    assert response.status_code == 302
    with app.app_context():
        report = one("SELECT * FROM item_report WHERE title=?", ("Test found camera",))
        item_id = report["itemID"]
        assert len(all_rows("SELECT * FROM belongsTo WHERE itemID=?", (item_id,))) == 2
        images = all_rows("SELECT * FROM images WHERE itemID=?", (item_id,))
        assert len(images) == 2
        for image in images:
            assert (
                Path(app.config["UPLOAD_FOLDER"]) / image["imageURL"].split("/")[-1]
            ).is_file()
    assert client.get(response.location).status_code == 200
    assert (
        post(
            client,
            f"/items/{item_id}/edit",
            form(title="Updated camera", categoryIDs=["1"]),
        ).status_code
        == 302
    )
    with app.app_context():
        assert (
            one("SELECT title FROM item_report WHERE itemID=?", (item_id,))["title"]
            == "Updated camera"
        )
        assert len(all_rows("SELECT * FROM belongsTo WHERE itemID=?", (item_id,))) == 1
        assert len(all_rows("SELECT * FROM images WHERE itemID=?", (item_id,))) == 2


def test_validation_and_upload_rollback(client, app):
    login(client)
    assert post(client, "/items/new", form(title="   ")).status_code == 400
    assert post(client, "/items/new", form(categoryIDs=[])).status_code == 400
    assert post(client, "/items/new", form(categoryIDs=["999"])).status_code == 400
    assert (
        post(
            client,
            "/items/new",
            form(reportDate=(date.today() + timedelta(days=1)).isoformat()),
        ).status_code
        == 400
    )
    assert (
        post(
            client, "/items/new", form(photos=[(BytesIO(b"not an image"), "evil.jpg")])
        ).status_code
        == 400
    )
    assert (
        post(
            client, "/items/new", form(photos=[photo(), (BytesIO(b"bad"), "bad.png")])
        ).status_code
        == 400
    )
    assert (
        post(client, "/items/new", form(photos=[photo() for _ in range(6)])).status_code
        == 400
    )
    assert (
        post(
            client,
            "/items/new",
            form(photos=[(BytesIO(b"x" * (5 * 1024 * 1024 + 1)), "large.jpg")]),
        ).status_code
        == 400
    )
    with app.app_context():
        assert one("SELECT COUNT(*) AS n FROM item_report")["n"] == 25
    assert not list(Path(app.config["UPLOAD_FOLDER"]).iterdir())


def test_ownership_and_delete_confirmation(client, app):
    login(client, "maya@virginia.edu")
    assert client.get("/items/1/edit").status_code == 403
    assert post(client, "/items/1/edit", form()).status_code == 403
    assert post(client, "/items/1/delete", {"confirm": "delete"}).status_code == 403
    assert post(client, "/items/1/images/1/delete").status_code == 403
    post(client, "/auth/logout")
    login(client)
    assert client.get("/items/1/delete").status_code == 200
    assert post(client, "/items/1/delete").status_code == 400
    assert post(client, "/items/1/delete", {"confirm": "delete"}).status_code == 302
    assert client.get("/items/1").status_code == 404
    with app.app_context():
        for table in ("images", "belongsTo", "claim"):
            assert not all_rows(f"SELECT * FROM {table} WHERE itemID=1")


def test_image_removal_and_report_file_cleanup(client, app):
    login(client)
    post(client, "/items/new", form(photos=[photo(), photo()]))
    with app.app_context():
        item_id = one("SELECT itemID FROM item_report WHERE title='Test found camera'")[
            "itemID"
        ]
        images = all_rows("SELECT * FROM images WHERE itemID=?", (item_id,))
    assert (
        post(
            client, f"/items/{item_id}/images/{images[0]['imageID']}/delete"
        ).status_code
        == 302
    )
    assert len(list(Path(app.config["UPLOAD_FOLDER"]).iterdir())) == 1
    assert (
        post(client, f"/items/{item_id}/delete", {"confirm": "delete"}).status_code
        == 302
    )
    assert not list(Path(app.config["UPLOAD_FOLDER"]).iterdir())
    assert client.get("/uploads/../../.env").status_code == 404


def test_combined_filters_and_no_duplicate_reports(client, app):
    today = date.today().isoformat()
    page = client.get(
        f"/items/?q=laptop&category_id=1&location_id=1&status=open&date_from={today}&date_to={today}"
    )
    assert page.status_code == 200
    assert b"1 matching report" in page.data
    assert page.data.count(b'class="report-row"') == 1
    assert b"Black laptop" in page.data
    assert b"No reports found" in client.get("/items/?q=no-such-item").data
    assert b"3 matching reports" in client.get("/items/?status=matched").data
    assert (
        client.get("/items/?date_from=2026-12-31&date_to=2026-01-01").status_code == 400
    )
    assert client.get("/items/?sort=DROP%20TABLE").status_code == 400
    assert client.get("/items/?category_id=abc").status_code == 400
    assert b"0 matching reports" in client.get("/items/?q=%25").data


def test_pagination_and_image_limit(client, app):
    assert client.get("/items/").data.count(b'class="report-row"') == 12
    assert client.get("/items/?page=2").data.count(b'class="report-row"') == 12
    assert client.get("/items/?page=3").data.count(b'class="report-row"') == 1
    assert client.get("/items/?page=0").status_code == 400
    assert b"Page 3 of 3" in client.get("/items/?page=100").data
    newest = client.get("/items/?sort=newest").data
    oldest = client.get("/items/?sort=oldest").data
    assert newest != oldest
    login(client)
    # Report 1 starts with two sample images, so four more exceeds the cap.
    assert (
        post(
            client, "/items/1/edit", form(photos=[photo() for _ in range(4)])
        ).status_code
        == 400
    )
    with app.app_context():
        assert (
            one("SELECT title FROM item_report WHERE itemID=1")["title"]
            == "Black laptop"
        )
    assert not list(Path(app.config["UPLOAD_FOLDER"]).iterdir())


def test_failure_after_moving_file_rolls_back(client, app, monkeypatch):
    import app.items.services as services

    original = services.run

    def fail_image_insert(sql, params=()):
        if sql.startswith("INSERT INTO images"):
            raise RuntimeError("Simulated persistence failure")
        return original(sql, params)

    monkeypatch.setattr(services, "run", fail_image_insert)
    login(client)
    import pytest

    with pytest.raises(RuntimeError):
        post(client, "/items/new", form(photos=[photo()]))
    with app.app_context():
        assert one("SELECT COUNT(*) AS n FROM item_report")["n"] == 25
    assert not list(Path(app.config["UPLOAD_FOLDER"]).iterdir())
