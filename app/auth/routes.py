"""Account, session, and private profile endpoints."""

import re

from flask import flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from ..db import INTEGRITY_ERRORS, run, transaction
from ..security import login_required, safe_next, text_field
from . import bp, queries


def account_page(error=None, code=200):
    return render_template(
        "auth/index.html",
        error=error,
        form=request.form,
        next_url=request.values.get("next", ""),
    ), code


@bp.get("/")
def index():
    if g.user:
        return redirect(url_for("dashboard.index"))
    return account_page()


@bp.post("/register")
def register():
    try:
        name = text_field(request.form, "name", "Name", 100)
        email = text_field(request.form, "email", "Email", 254).lower()
        if not re.fullmatch(r"[a-z0-9][a-z0-9._%+\-]*@virginia\.edu", email):
            raise ValueError("Use a valid @virginia.edu email address.")
        password = request.form.get("password", "")
        if not 8 <= len(password) <= 128:
            raise ValueError("Password must contain 8–128 characters.")
        if password != request.form.get("confirm_password"):
            raise ValueError("The passwords do not match.")
        with transaction():
            user_id = queries.create(name, email, generate_password_hash(password))
    except ValueError as exc:
        return account_page(str(exc), 400)
    except INTEGRITY_ERRORS:
        return account_page("An account with that email already exists.", 409)
    next_url = safe_next(request.form.get("next"))
    session.clear()
    session["user_id"] = user_id
    flash("Welcome to HoosFind. Your account is ready.", "success")
    return redirect(next_url)


@bp.post("/login")
def login():
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    user = queries.by_email(email) if len(email) <= 254 else None
    if (
        not user
        or len(password) > 128
        or not check_password_hash(user["passwordHash"], password)
    ):
        return account_page("Email or password is incorrect.", 400)
    next_url = safe_next(request.form.get("next"))
    session.clear()
    session["user_id"] = user["userID"]
    flash("You are signed in.", "success")
    return redirect(next_url)


@bp.post("/logout")
def logout():
    session.clear()
    flash("You have signed out.", "success")
    return redirect(url_for("items.index"))


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    error = None
    code = 200
    if request.method == "POST":
        name = request.form.get("name", "")
        phone_text = request.form.get("phones", "")
        try:
            name = text_field(request.form, "name", "Name", 100)
            phone_numbers = [p.strip() for p in phone_text.splitlines() if p.strip()]
            if len(phone_numbers) > 10:
                raise ValueError("Use at most 10 phone numbers.")
            if len(set(phone_numbers)) != len(phone_numbers):
                raise ValueError("Remove duplicate phone numbers.")
            if any(
                len(p) > 25
                or not re.fullmatch(r"[+0-9() .\-]{3,25}", p)
                or sum(c.isdigit() for c in p) < 3
                for p in phone_numbers
            ):
                raise ValueError("Use valid phone numbers of at most 25 characters.")
            with transaction():
                run(
                    "UPDATE user_account SET name = ? WHERE userID = ?",
                    (name, g.user["userID"]),
                )
                run("DELETE FROM user_phone WHERE userID = ?", (g.user["userID"],))
                for phone in phone_numbers:
                    run(
                        "INSERT INTO user_phone(userID,phoneNumber) VALUES (?,?)",
                        (g.user["userID"], phone),
                    )
            flash("Profile saved.", "success")
            return redirect(url_for("auth.profile"))
        except ValueError as exc:
            error, code = str(exc), 400
    else:
        name = g.user["name"]
        phone_text = "\n".join(
            p["phoneNumber"] for p in queries.phones(g.user["userID"])
        )
    return render_template(
        "auth/profile.html", name=name, phones=phone_text, error=error
    ), code
