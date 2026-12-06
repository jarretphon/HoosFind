from app.db import fetch_all


def my_reports(user_id):
    return fetch_all(
        """
        SELECT r.itemID, r.title, r.reportType, r.status, r.reportDate, l.locationName
        FROM item_report r JOIN location l ON l.locationID = r.locationID
        WHERE r.userID = %s ORDER BY r.reportDate DESC, r.itemID DESC
        """,
        (user_id,),
    )


def submitted_claims(user_id):
    return fetch_all(
        """
        SELECT c.claimID, c.message, c.claimDate, c.claimStatus, r.itemID, r.title
        FROM claim c JOIN item_report r ON r.itemID = c.itemID
        WHERE c.userID = %s ORDER BY c.claimDate DESC, c.claimID DESC
        """,
        (user_id,),
    )


def received_claims(user_id):
    return fetch_all(
        """
        SELECT c.claimID, c.claimDate, c.claimStatus, r.itemID, r.title, u.name AS claimant
        FROM claim c
        JOIN item_report r ON r.itemID = c.itemID
        JOIN user_account u ON u.userID = c.userID
        WHERE r.userID = %s ORDER BY c.claimDate DESC, c.claimID DESC
        """,
        (user_id,),
    )
