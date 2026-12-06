"""Parameterized account queries."""
from ..db import all_rows, one, run


def by_email(email):
    return one("SELECT * FROM user_account WHERE email = ?", (email,))


def phones(user_id):
    return all_rows("SELECT phoneNumber FROM user_phone WHERE userID = ? ORDER BY phoneNumber", (user_id,))


def create(name, email, password_hash):
    return run("INSERT INTO user_account(name,email,passwordHash) VALUES (?,?,?)", (name,email,password_hash))[0]
