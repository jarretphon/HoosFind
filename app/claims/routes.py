"""Claim actions, restricted to the claimant or report creator as appropriate."""
from flask import flash, g, redirect, render_template, request, url_for

from . import bp, queries, services
from ..items.routes import get_report
from ..security import login_required, text_field


@bp.post("/items/<int:item_id>")
@login_required
def submit(item_id):
    try:
        message = text_field(request.form,"message","Identifying details",1000)
    except ValueError as exc:
        from ..db import one
        report = get_report(item_id)
        claim = one("SELECT * FROM claim WHERE itemID=? AND userID=?",(item_id,g.user["userID"]))
        return render_template("items/detail.html",report=report,my_claim=claim,error=str(exc),
                               claim_message=request.form.get("message",""),back_url=url_for("items.index")),400
    services.submit(item_id,g.user["userID"],message)
    flash("Claim submitted. Track the decision in your dashboard.","success")
    return redirect(url_for("dashboard.index",tab="submitted"))


@bp.get("/items/<int:item_id>")
@login_required
def review(item_id):
    report = get_report(item_id,owner=True)
    return render_template("claims/review.html",report=report,claims=queries.for_report(item_id))


@bp.post("/<int:claim_id>/decision")
@login_required
def decision(claim_id):
    services.decide(claim_id,g.user["userID"],request.form.get("decision", ""))
    claim = queries.get(claim_id)
    flash("Claim decision saved.","success")
    return redirect(url_for("claims.review",item_id=claim["itemID"]))


@bp.post("/<int:claim_id>/withdraw")
@login_required
def withdraw(claim_id):
    services.withdraw(claim_id,g.user["userID"])
    flash("Pending claim withdrawn.","success")
    return redirect(url_for("dashboard.index",tab="submitted"))
