"""Private claim retrieval; authorization is enforced by the caller."""
from ..db import all_rows, one


def for_report(item_id):
    return all_rows("""SELECT c.*,u.name AS claimantName FROM claim c
        JOIN user_account u ON c.userID=u.userID WHERE c.itemID=?
        ORDER BY CASE WHEN c.claimStatus='PENDING' THEN 0 ELSE 1 END,c.claimDate DESC,c.claimID DESC""",(item_id,))


def get(claim_id):
    return one("SELECT * FROM claim WHERE claimID=?",(claim_id,))
