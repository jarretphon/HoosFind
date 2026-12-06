"""Atomic submission, decisions and withdrawal in both database modes."""
from flask import abort, current_app
import mysql.connector

from ..db import get_db, lock_report, one, run, transaction


def submit(item_id,user_id,message):
    with transaction():
        report = lock_report(item_id)
        if not report:
            abort(404,"This report no longer exists.")
        if report["userID"] == user_id:
            abort(403,"You cannot claim an item you reported.")
        if one("SELECT claimID FROM claim WHERE itemID=? AND claimStatus='ACCEPTED'",(item_id,)):
            abort(409,"This item is already matched.")
        if one("SELECT claimID FROM claim WHERE itemID=? AND userID=?",(item_id,user_id)):
            abort(409,"You already submitted a claim for this item.")
        run("INSERT INTO claim(message,userID,itemID) VALUES (?,?,?)",(message,user_id,item_id))


def decide(claim_id,owner_id,decision):
    if decision not in {"ACCEPTED","REJECTED"}:
        abort(400,"Choose Accept or Reject.")
    if current_app.config["DATABASE_MODE"] == "mysql":
        cursor = get_db().cursor()
        try:
            cursor.callproc("decide_claim",(decision,claim_id,owner_id))
            for result in cursor.stored_results():
                result.fetchall()
        except mysql.connector.Error as exc:
            if exc.errno == 1644:
                status = {"NOT_FOUND":404,"FORBIDDEN":403,"CONFLICT":409,"INVALID_DECISION":400}.get(exc.msg)
                if status:
                    abort(status,"Claim decision could not be applied; it may have changed. Refresh and try again.")
            raise
        finally:
            cursor.close()
        return
    with transaction():
        suffix = " FOR UPDATE" if current_app.config["DATABASE_MODE"] == "mysql" else ""
        claim = one("SELECT * FROM claim WHERE claimID=?" + suffix,(claim_id,))
        if not claim:
            abort(404)
        report = lock_report(claim["itemID"])
        if report["userID"] != owner_id:
            abort(403,"Only the report creator can decide claims.")
        if claim["claimStatus"] != "PENDING":
            abort(409,"This claim was already decided. Refresh to see its current status.")
        if decision == "ACCEPTED" and one("SELECT claimID FROM claim WHERE itemID=? AND claimStatus='ACCEPTED'",(claim["itemID"],)):
            abort(409,"This report already has an accepted claim.")
        run("UPDATE claim SET claimStatus=? WHERE claimID=?",(decision,claim_id))
        if decision == "ACCEPTED":
            run("UPDATE claim SET claimStatus='REJECTED' WHERE itemID=? AND claimStatus='PENDING'",(claim["itemID"],))


def withdraw(claim_id,user_id):
    with transaction():
        initial = one("SELECT itemID FROM claim WHERE claimID=?",(claim_id,))
        if not initial:
            abort(404)
        lock_report(initial["itemID"])
        suffix = " FOR UPDATE" if current_app.config["DATABASE_MODE"] == "mysql" else ""
        claim = one("SELECT * FROM claim WHERE claimID=?" + suffix,(claim_id,))
        if not claim:
            abort(404)
        if claim["userID"] != user_id:
            abort(403)
        if claim["claimStatus"] != "PENDING":
            abort(409,"Only pending claims can be withdrawn.")
        run("DELETE FROM claim WHERE claimID=? AND userID=? AND claimStatus='PENDING'",(claim_id,user_id))
