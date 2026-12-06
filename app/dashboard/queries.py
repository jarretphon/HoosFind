"""Separate aggregates prevent category/image joins inflating dashboard counts."""
from ..db import all_rows, one
from ..items.queries import BASE, MATCHED, enrich


def summary(user_id):
    return {
        "open":one("SELECT COUNT(*) AS n FROM item_report r WHERE r.userID=? AND NOT "+MATCHED,(user_id,))["n"],
        "submitted":one("SELECT COUNT(*) AS n FROM claim WHERE userID=?",(user_id,))["n"],
        "review":one("SELECT COUNT(*) AS n FROM claim c JOIN item_report r ON c.itemID=r.itemID WHERE r.userID=? AND c.claimStatus='PENDING'",(user_id,))["n"],
    }


def reports(user_id):
    return enrich(all_rows(BASE+" WHERE r.userID=? ORDER BY r.reportDate DESC,r.itemID DESC",(user_id,)))


def claims(user_id,received=False):
    condition = "r.userID=?" if received else "c.userID=?"
    return all_rows("""SELECT c.*,r.title,u.name AS claimantName,creator.name AS reporterName
        FROM claim c JOIN item_report r ON c.itemID=r.itemID
        JOIN user_account u ON c.userID=u.userID
        JOIN user_account creator ON r.userID=creator.userID WHERE """+condition+" ORDER BY c.claimDate DESC,c.claimID DESC",(user_id,))
