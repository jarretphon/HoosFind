from app.db import all_rows, one
from conftest import login, post
from werkzeug.security import check_password_hash
import pytest


def test_register_and_private_password_hash(client, app):
    response = post(
        client,
        "/auth/register",
        {
            "name": "New Hoo",
            "email": "NEW.HOO@VIRGINIA.EDU",
            "password": "StrongPassword1!",
            "confirm_password": "StrongPassword1!",
        },
    )
    assert response.status_code == 302
    with app.app_context():
        user = one(
            "SELECT * FROM user_account WHERE email=?", ("new.hoo@virginia.edu",)
        )
        assert user["name"] == "New Hoo"
        assert user["passwordHash"] != "StrongPassword1!"
        assert check_password_hash(user["passwordHash"], "StrongPassword1!")
    assert b"Welcome back, New" in client.get("/dashboard/").data


def test_domain_validation_and_duplicate_registration(client):
    payload = {
        "name": "Test",
        "email": "test@example.com",
        "password": "Password123",
        "confirm_password": "Password123",
    }
    assert post(client, "/auth/register", payload).status_code == 400
    payload["email"] = "test@virginia.edu.evil.test"
    assert post(client, "/auth/register", payload).status_code == 400
    payload["email"] = "alex@virginia.edu"
    assert post(client, "/auth/register", payload).status_code == 409
    payload["email"] = "new@virginia.edu"
    payload["confirm_password"] = "wrong"
    assert post(client, "/auth/register", payload).status_code == 400


def test_login_logout_and_safe_redirect(client):
    assert client.get("/dashboard/").status_code == 302
    assert (
        post(
            client, "/auth/login", {"email": "alex@virginia.edu", "password": "wrong"}
        ).status_code
        == 400
    )
    response = post(
        client,
        "/auth/login",
        {
            "email": "alex@virginia.edu",
            "password": "HoosFind2026!",
            "next": "https://evil.test",
        },
    )
    assert response.location == "/dashboard/"
    assert client.get("/dashboard/").status_code == 200
    assert client.get("/auth/logout").status_code == 405
    assert post(client, "/auth/logout").status_code == 302
    assert client.get("/dashboard/").status_code == 302


def test_profile_phones_and_public_privacy(client, app):
    login(client)
    assert (
        post(
            client,
            "/auth/profile",
            {"name": "Alex Updated", "phones": "434-555-0100\n+1 703 555 0101"},
        ).status_code
        == 302
    )
    with app.app_context():
        assert (
            one("SELECT name FROM user_account WHERE userID=1")["name"]
            == "Alex Updated"
        )
        assert len(all_rows("SELECT * FROM user_phone WHERE userID=1")) == 2
        assert (
            one("SELECT name FROM user_account WHERE userID=2")["name"] == "Maya Patel"
        )
    assert (
        post(
            client, "/auth/profile", {"name": "Alex", "phones": "123\n123"}
        ).status_code
        == 400
    )
    assert (
        post(
            client, "/auth/profile", {"name": "Alex", "phones": "not-a-phone"}
        ).status_code
        == 400
    )
    page = client.get("/items/1").data
    assert b"434-555-0100" not in page
    assert b"alex@virginia.edu" not in page


def test_csrf_and_invalid_sessions(client):
    assert (
        client.post(
            "/auth/login",
            data={"email": "alex@virginia.edu", "password": "HoosFind2026!"},
        ).status_code
        == 400
    )
    client.get("/auth/")
    assert (
        client.post("/auth/login", data={"csrf_token": "invalid-☀"}).status_code == 400
    )
    login(client)
    assert client.post("/items/1/delete", data={"confirm": "delete"}).status_code == 400
    with client.session_transaction() as session:
        session["user_id"] = 999999
    assert client.get("/dashboard/").status_code == 302


def test_profile_save_rolls_back_name_and_phones_on_failure(client, app, monkeypatch):
    from app.auth import queries

    login(client)
    with app.app_context():
        original_name = queries.by_id(1)["name"]
        original_phones = queries.phones(1)

    add_phone = queries.add_phone

    def fail_second_phone(user_id, phone_number):
        if phone_number == "703-555-0102":
            raise RuntimeError("Simulated phone persistence failure")
        add_phone(user_id, phone_number)

    monkeypatch.setattr(queries, "add_phone", fail_second_phone)
    with pytest.raises(RuntimeError):
        post(
            client,
            "/auth/profile",
            {"name": "Unsaved name", "phones": "434-555-0101\n703-555-0102"},
        )

    with app.app_context():
        assert queries.by_id(1)["name"] == original_name
        assert queries.phones(1) == original_phones


def test_malformed_next_redirect_stays_local(client):
    response = post(
        client,
        "/auth/login",
        {
            "email": "alex@virginia.edu",
            "password": "HoosFind2026!",
            "next": "//[invalid",
        },
    )
    assert response.status_code == 302
    assert response.location == "/dashboard/"
