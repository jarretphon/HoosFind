from app.db import fetch_all, fetch_one, get_db


def reviewable_report(item_id, user_id):
    return fetch_one(
        """
        SELECT itemID, title, status FROM item_report
        WHERE itemID = %s AND userID = %s AND reportType = 'FOUND'
        """,
        (item_id, user_id),
    )


def claims_for_report(item_id, user_id):
    return fetch_all(
        """
        SELECT c.claimID, c.message, c.claimDate, c.claimStatus, u.name AS claimant
        FROM claim c
        JOIN item_report r ON r.itemID = c.itemID
        JOIN user_account u ON u.userID = c.userID
        WHERE c.itemID = %s AND r.userID = %s
        ORDER BY c.claimStatus = 'PENDING' DESC, c.claimDate DESC, c.claimID DESC
        """,
        (item_id, user_id),
    )


def submit(item_id, user_id, message):
    with get_db().cursor() as cursor:
        cursor.execute("CALL submit_claim(%s, %s, %s)", (item_id, user_id, message))


def decide(decision, claim_id, user_id):
    with get_db().cursor() as cursor:
        cursor.execute("CALL decide_claim(%s, %s, %s)", (decision, claim_id, user_id))
