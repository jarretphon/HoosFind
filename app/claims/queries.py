"""Claim SQL and MySQL procedure access; callers enforce authorization."""
import mysql.connector
from flask import current_app

from ..db import all_rows, get_db, one, run


class DecisionError(Exception):
    """A business-rule rejection reported by the MySQL decision procedure."""

    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


def for_report(item_id):
    return all_rows("""SELECT c.*,u.name AS claimantName FROM claim c
        JOIN user_account u ON c.userID=u.userID WHERE c.itemID=?
        ORDER BY CASE WHEN c.claimStatus='PENDING' THEN 0 ELSE 1 END,c.claimDate DESC,c.claimID DESC""",(item_id,))


def get(claim_id, for_update=False):
    suffix = " FOR UPDATE" if for_update and current_app.config["DATABASE_MODE"] == "mysql" else ""
    return one("SELECT * FROM claim WHERE claimID=?" + suffix, (claim_id,))


def for_user_report(item_id, user_id):
    return one("SELECT * FROM claim WHERE itemID=? AND userID=?", (item_id, user_id))


def accepted_for_report(item_id):
    return one(
        "SELECT claimID FROM claim WHERE itemID=? AND claimStatus='ACCEPTED'", (item_id,)
    )


def create(item_id, user_id, message):
    run("INSERT INTO claim(message,userID,itemID) VALUES (?,?,?)", (message, user_id, item_id))


def set_status(claim_id, status):
    run("UPDATE claim SET claimStatus=? WHERE claimID=?", (status, claim_id))


def reject_pending(item_id):
    run("UPDATE claim SET claimStatus='REJECTED' WHERE itemID=? AND claimStatus='PENDING'", (item_id,))


def delete_pending(claim_id, user_id):
    run("DELETE FROM claim WHERE claimID=? AND userID=? AND claimStatus='PENDING'", (claim_id, user_id))


def decide_with_procedure(claim_id, owner_id, decision):
    """Call the MySQL procedure, which owns its transaction and row locks."""
    cursor = get_db().cursor()
    try:
        cursor.callproc("decide_claim", (decision, claim_id, owner_id))
        for result in cursor.stored_results():
            result.fetchall()
    except mysql.connector.Error as exc:
        if exc.errno == 1644 and exc.msg in {"NOT_FOUND", "FORBIDDEN", "CONFLICT", "INVALID_DECISION"}:
            raise DecisionError(exc.msg) from exc
        raise
    finally:
        cursor.close()
