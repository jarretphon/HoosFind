"""Parameterized account queries."""
from ..db import all_rows, one, run


def by_email(email):
    return one("SELECT * FROM user_account WHERE email = ?", (email,))


def by_id(user_id):
    """Return only the account fields needed by the signed-in session."""
    return one(
        "SELECT userID, name, email FROM user_account WHERE userID = ?", (user_id,)
    )


def phones(user_id):
    return all_rows("SELECT phoneNumber FROM user_phone WHERE userID = ? ORDER BY phoneNumber", (user_id,))


def create(name, email, password_hash):
    return run("INSERT INTO user_account(name,email,passwordHash) VALUES (?,?,?)", (name,email,password_hash))[0]


def update_name(user_id, name):
    run("UPDATE user_account SET name = ? WHERE userID = ?", (name, user_id))


def delete_phones(user_id):
    run("DELETE FROM user_phone WHERE userID = ?", (user_id,))


def add_phone(user_id, phone_number):
    run(
        "INSERT INTO user_phone(userID,phoneNumber) VALUES (?,?)",
        (user_id, phone_number),
    )
