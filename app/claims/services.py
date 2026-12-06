"""Atomic submission, decisions and withdrawal in both database modes."""
from flask import abort, current_app

from ..db import transaction
from ..items import queries as item_queries
from . import queries


def submit(item_id,user_id,message):
    with transaction():
        report = item_queries.lock_report(item_id)
        if not report:
            abort(404,"This report no longer exists.")
        if report["userID"] == user_id:
            abort(403,"You cannot claim an item you reported.")
        if queries.accepted_for_report(item_id):
            abort(409,"This item is already matched.")
        if queries.for_user_report(item_id, user_id):
            abort(409,"You already submitted a claim for this item.")
        queries.create(item_id, user_id, message)


def decide(claim_id,owner_id,decision):
    if decision not in {"ACCEPTED","REJECTED"}:
        abort(400,"Choose Accept or Reject.")
    if current_app.config["DATABASE_MODE"] == "mysql":
        try:
            queries.decide_with_procedure(claim_id, owner_id, decision)
        except queries.DecisionError as exc:
            status = {"NOT_FOUND":404,"FORBIDDEN":403,"CONFLICT":409,"INVALID_DECISION":400}[exc.reason]
            abort(status,"Claim decision could not be applied; it may have changed. Refresh and try again.")
        return
    with transaction():
        claim = queries.get(claim_id, for_update=True)
        if not claim:
            abort(404)
        report = item_queries.lock_report(claim["itemID"])
        if report["userID"] != owner_id:
            abort(403,"Only the report creator can decide claims.")
        if claim["claimStatus"] != "PENDING":
            abort(409,"This claim was already decided. Refresh to see its current status.")
        if decision == "ACCEPTED" and queries.accepted_for_report(claim["itemID"]):
            abort(409,"This report already has an accepted claim.")
        queries.set_status(claim_id, decision)
        if decision == "ACCEPTED":
            queries.reject_pending(claim["itemID"])


def withdraw(claim_id,user_id):
    with transaction():
        initial = queries.get(claim_id)
        if not initial:
            abort(404)
        item_queries.lock_report(initial["itemID"])
        claim = queries.get(claim_id, for_update=True)
        if not claim:
            abort(404)
        if claim["userID"] != user_id:
            abort(403)
        if claim["claimStatus"] != "PENDING":
            abort(409,"Only pending claims can be withdrawn.")
        queries.delete_pending(claim_id, user_id)
