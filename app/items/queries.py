from app.db import fetch_all, fetch_one

LOCATION_DETAILS = """
    l.locationName, b.block, b.floor, b.roomNumber, o.closestLandmark, o.area
"""

LOCATION_JOINS = """
    LEFT JOIN building b ON b.locationID = l.locationID
    LEFT JOIN outdoors o ON o.locationID = l.locationID
"""


def report_list(filters):
    conditions = []
    params = []
    if filters["q"]:
        conditions.append("(LOCATE(%s, r.title) > 0 OR LOCATE(%s, r.description) > 0)")
        params.extend([filters["q"], filters["q"]])
    if filters["category"]:
        conditions.append(
            "EXISTS (SELECT 1 FROM belongsTo bt WHERE bt.itemID = r.itemID AND bt.categoryID = %s)"
        )
        params.append(filters["category"])
    if filters["status"] == "RESOLVED":
        conditions.append("r.status IN ('CLAIMED', 'RETURNED')")
    elif filters["status"]:
        conditions.append("r.status = %s")
        params.append(filters["status"])

    for key, condition in (
        ("type", "r.reportType = %s"),
        ("location", "r.locationID = %s"),
        ("from", "r.reportDate >= %s"),
        ("to", "r.reportDate <= %s"),
    ):
        if filters[key]:
            conditions.append(condition)
            params.append(filters[key])

    where = "WHERE " + " AND ".join(conditions) if conditions else ""
    order = "ASC" if filters["sort"] == "oldest" else "DESC"
    return fetch_all(
        f"""
        SELECT r.itemID, r.title, r.description, r.reportDate, r.reportType, r.status,
               {LOCATION_DETAILS},
               (SELECT imageURL FROM images i WHERE i.itemID = r.itemID
                ORDER BY i.imageID LIMIT 1) AS thumbnail,
               (SELECT GROUP_CONCAT(c.categoryName ORDER BY c.categoryName SEPARATOR ', ')
                FROM belongsTo bt JOIN category c ON c.categoryID = bt.categoryID
                WHERE bt.itemID = r.itemID) AS categoryNames
        FROM item_report r
        JOIN location l ON l.locationID = r.locationID
        {LOCATION_JOINS}
        {where}
        ORDER BY r.reportDate {order}, r.itemID {order}
        """,
        params,
    )


def get_report(item_id):
    return fetch_one(
        f"""
        SELECT r.*, u.name AS reporterName, {LOCATION_DETAILS}
        FROM item_report r
        JOIN user_account u ON u.userID = r.userID
        JOIN location l ON l.locationID = r.locationID
        {LOCATION_JOINS}
        WHERE r.itemID = %s
        """,
        (item_id,),
    )


def categories():
    return fetch_all("SELECT categoryID, categoryName FROM category ORDER BY categoryName")


def locations():
    return fetch_all("SELECT locationID, locationName FROM location ORDER BY locationName")


def report_categories(item_id):
    return fetch_all(
        """
        SELECT c.categoryID, c.categoryName FROM category c
        JOIN belongsTo bt ON c.categoryID = bt.categoryID
        WHERE bt.itemID = %s ORDER BY c.categoryName
        """,
        (item_id,),
    )


def photos(item_id):
    return fetch_all(
        "SELECT imageID, imageURL FROM images WHERE itemID = %s ORDER BY imageID",
        (item_id,),
    )


def lock_owned_report(cursor, item_id, user_id):
    cursor.execute(
        "SELECT reportType, status FROM item_report WHERE itemID = %s AND userID = %s FOR UPDATE",
        (item_id, user_id),
    )
    return cursor.fetchone()


def replace_categories(cursor, item_id, category_ids):
    cursor.execute("DELETE FROM belongsTo WHERE itemID = %s", (item_id,))
    cursor.executemany(
        "INSERT INTO belongsTo (itemID, categoryID) VALUES (%s, %s)",
        [(item_id, category_id) for category_id in category_ids],
    )
