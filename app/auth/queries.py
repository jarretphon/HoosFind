from app.db import fetch_all, fetch_one, transaction


def account_by_email(email):
    return fetch_one(
        "SELECT userID, passwordHash FROM user_account WHERE email = %s",
        (email,),
    )


def account_by_id(user_id):
    return fetch_one(
        "SELECT userID, name, email FROM user_account WHERE userID = %s",
        (user_id,),
    )


def create_account(name, email, password_hash):
    with transaction() as cursor:
        cursor.execute(
            "INSERT INTO user_account (name, email, passwordHash) VALUES (%s, %s, %s)",
            (name, email, password_hash),
        )
        return cursor.lastrowid


def phone_numbers(user_id):
    return fetch_all(
        "SELECT phoneNumber FROM user_phone WHERE userID = %s ORDER BY phoneNumber",
        (user_id,),
    )


def update_account(user_id, name, phones):
    with transaction() as cursor:
        cursor.execute("UPDATE user_account SET name = %s WHERE userID = %s", (name, user_id))
        cursor.execute("DELETE FROM user_phone WHERE userID = %s", (user_id,))
        if phones:
            cursor.executemany(
                "INSERT INTO user_phone (userID, phoneNumber) VALUES (%s, %s)",
                [(user_id, phone) for phone in phones],
            )
