"""Account writes and profile transactions; inputs are validated by the routes."""

from werkzeug.security import generate_password_hash

from ..db import INTEGRITY_ERRORS, transaction
from . import queries


class EmailAlreadyRegistered(Exception):
    """A registration conflicts with an existing account."""


def register(name, email, password):
    password_hash = generate_password_hash(password)
    try:
        with transaction():
            return queries.create(name, email, password_hash)
    except INTEGRITY_ERRORS as exc:
        raise EmailAlreadyRegistered from exc


def update_profile(user_id, name, phone_numbers):
    """Save the name and complete phone list together, or roll back both."""
    with transaction():
        queries.update_name(user_id, name)
        queries.delete_phones(user_id)
        for phone_number in phone_numbers:
            queries.add_phone(user_id, phone_number)
