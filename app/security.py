"""Session authentication, CSRF protection, and small form validation helpers."""

import hmac
import secrets
from functools import wraps
from urllib.parse import urlsplit

from flask import abort, g, redirect, request, session, url_for

def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.index", next=request.full_path.rstrip("?")))
        return view(*args, **kwargs)

    return wrapped


def safe_next(value, default="dashboard.index"):
    if value and any(ord(char) < 32 or ord(char) == 127 for char in value):
        return url_for(default)
    try:
        parsed = urlsplit(value or "")
    except ValueError:
        return url_for(default)
    if (
        value
        and value.startswith("/")
        and not value.startswith("//")
        and not parsed.netloc
        and not parsed.scheme
        and "\\" not in value
    ):
        return value
    return url_for(default)


def text_field(form, name, label, maximum, required=True):
    value = form.get(name, "").strip()
    if required and not value:
        raise ValueError(f"{label} is required.")
    if len(value) > maximum:
        raise ValueError(f"{label} must be at most {maximum} characters.")
    return value


def init_app(app):
    # Import after security helpers are defined: auth routes use those helpers.
    from .auth import queries as auth_queries

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def protect_request():
        g.user = None
        if request.endpoint == "static":
            return
        if (
            request.method in {"POST", "PUT", "PATCH", "DELETE"}
            and app.config["CSRF_ENABLED"]
        ):
            expected = session.get("csrf_token", "")
            actual = request.form.get("csrf_token", "")
            if not expected or not hmac.compare_digest(
                expected.encode(), actual.encode()
            ):
                abort(400, "This form expired. Refresh the page and try again.")
        user_id = session.get("user_id")
        if user_id is not None:
            g.user = auth_queries.by_id(user_id)
            if g.user is None:
                session.clear()
