import re
from functools import wraps

from flask import flash, g, redirect, render_template, request, session, url_for
from pymysql.err import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from . import bp, queries


@bp.before_app_request
def load_user():
    user_id = session.get("user_id")
    g.user = queries.account_by_id(user_id) if user_id is not None else None


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Log in to continue.", "info")
            return redirect(url_for("auth.access"))
        return view(*args, **kwargs)

    return wrapped


def sign_in(user_id):
    session.clear()
    session["user_id"] = user_id
    return redirect(url_for("dashboard.index"))


@bp.get("/")
def access():
    if g.user:
        return redirect(url_for("dashboard.index"))
    return render_template("auth/access.html")


@bp.post("/login")
def login():
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    user = queries.account_by_email(email) if 0 < len(email) <= 254 else None
    if user and len(password) <= 256 and check_password_hash(user["passwordHash"], password):
        return sign_in(user["userID"])
    flash("Check your email and password.", "error")
    return render_template("auth/access.html", login_email=email), 400


@bp.post("/register")
def register():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirmation = request.form.get("confirm_password", "")

    error = None
    if not name or len(name) > 100:
        error = "Enter a name of up to 100 characters."
    elif len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        error = "Enter a valid email address."
    elif not 8 <= len(password) <= 256:
        error = "Use a password between 8 and 256 characters."
    elif password != confirmation:
        error = "The passwords do not match."

    if error is None:
        try:
            return sign_in(queries.create_account(name, email, generate_password_hash(password)))
        except IntegrityError as exc:
            if exc.args[0] != 1062:
                raise
            error = "This email is already registered."

    flash(error, "error")
    return render_template("auth/access.html", register_name=name, register_email=email), 400


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("items.browse"))


@bp.route("/account", methods=("GET", "POST"))
@login_required
def account():
    user_id = g.user["userID"]
    if request.method == "GET":
        phones = "\n".join(row["phoneNumber"] for row in queries.phone_numbers(user_id))
        return render_template("auth/account.html", name=g.user["name"], phones=phones)

    name = request.form.get("name", "").strip()
    phones = request.form.get("phones", "")
    numbers = list(dict.fromkeys(line.strip() for line in phones.splitlines() if line.strip()))
    if not name or len(name) > 100 or len(numbers) > 8 or any(len(number) > 25 for number in numbers):
        flash("Enter a name and up to eight phone numbers, one per line, with up to 25 characters each.", "error")
        return render_template("auth/account.html", name=name, phones=phones), 400

    queries.update_account(user_id, name, numbers)
    flash("Account details saved.", "success")
    return redirect(url_for("auth.account"))
