from flask import abort, flash, g, redirect, render_template, request, url_for
from pymysql.err import MySQLError

from app.auth.routes import login_required

from . import bp, queries
from .services import claim_error


@bp.post("/items/<int:item_id>")
@login_required
def submit(item_id):
    message = request.form.get("message", "").strip()
    if not 1 <= len(message) <= 1000:
        flash("Enter an identifying detail of up to 1,000 characters.", "error")
        return redirect(url_for("items.detail", item_id=item_id))

    try:
        queries.submit(item_id, g.user["userID"], message)
    except MySQLError as exc:
        error = claim_error(exc)
        if error is None:
            raise
        flash(error, "error")
        return redirect(url_for("items.detail", item_id=item_id))

    flash("Claim submitted.", "success")
    return redirect(url_for("dashboard.index", view="submitted"))


@bp.get("/items/<int:item_id>")
@login_required
def review(item_id):
    report = queries.reviewable_report(item_id, g.user["userID"])
    if report is None:
        abort(404)
    return render_template(
        "claims/review.html",
        report=report,
        claims=queries.claims_for_report(item_id, g.user["userID"]),
    )


@bp.post("/items/<int:item_id>/<int:claim_id>")
@login_required
def decide(item_id, claim_id):
    user_id = g.user["userID"]
    claims = queries.claims_for_report(item_id, user_id)
    if all(claim["claimID"] != claim_id for claim in claims):
        abort(404)

    decision = request.form.get("decision")
    if decision not in {"ACCEPTED", "REJECTED"}:
        abort(400)

    try:
        queries.decide(decision, claim_id, user_id)
    except MySQLError as exc:
        error = claim_error(exc)
        if error is None:
            raise
        flash(error, "error")
    else:
        flash("Claim accepted." if decision == "ACCEPTED" else "Claim rejected.", "success")
    return redirect(url_for("claims.review", item_id=item_id))
