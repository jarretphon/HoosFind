"""Parameterized report SQL; transaction boundaries belong to services."""
from flask import current_app

from ..db import all_rows, one, run

MATCHED = "EXISTS (SELECT 1 FROM claim ac WHERE ac.itemID=r.itemID AND ac.claimStatus='ACCEPTED')"
BASE = """SELECT r.*, u.name AS reporterName, l.locationName,
 b.block,b.floor,b.roomNumber,o.closestLandmark,o.area,
 """ + MATCHED + """ AS matched
 FROM item_report r JOIN user_account u ON r.userID=u.userID
 JOIN location l ON r.locationID=l.locationID
 LEFT JOIN building b ON l.locationID=b.locationID
 LEFT JOIN outdoors o ON l.locationID=o.locationID"""


def categories():
    return all_rows("SELECT * FROM category ORDER BY categoryName")


def locations():
    return all_rows("""SELECT l.*,b.block,b.floor,b.roomNumber,o.closestLandmark,o.area
        FROM location l LEFT JOIN building b ON l.locationID=b.locationID
        LEFT JOIN outdoors o ON l.locationID=o.locationID ORDER BY l.locationName""")


def enrich(reports):
    if not reports:
        return reports
    by_id = {r["itemID"]:r for r in reports}
    for report in reports:
        report["categories"],report["images"] = [],[]
    marks = ",".join("?" for _ in by_id)
    for category in all_rows(f"SELECT b.itemID,c.* FROM belongsTo b JOIN category c ON b.categoryID=c.categoryID WHERE b.itemID IN ({marks}) ORDER BY c.categoryName",list(by_id)):
        by_id[category["itemID"]]["categories"].append(category)
    for image in all_rows(f"SELECT * FROM images WHERE itemID IN ({marks}) ORDER BY uploadedAt,imageID",list(by_id)):
        by_id[image["itemID"]]["images"].append(image)
    return reports


def get(item_id):
    rows = enrich(all_rows(BASE+" WHERE r.itemID=?",(item_id,)))
    return rows[0] if rows else None


def lock_report(item_id):
    """Lock the report inside a service transaction before related writes."""
    suffix = " FOR UPDATE" if current_app.config["DATABASE_MODE"] == "mysql" else ""
    return one("SELECT * FROM item_report WHERE itemID = ?" + suffix, (item_id,))


def location_exists(location_id):
    return one("SELECT locationID FROM location WHERE locationID=?", (location_id,)) is not None


def existing_categories(category_ids):
    if not category_ids:
        return []
    marks = ",".join("?" for _ in category_ids)
    return all_rows(
        f"SELECT categoryID FROM category WHERE categoryID IN ({marks})", category_ids
    )


def location_subtype_count(location_id):
    return one(
        "SELECT (SELECT COUNT(*) FROM building WHERE locationID=?) "
        "+ (SELECT COUNT(*) FROM outdoors WHERE locationID=?) AS n",
        (location_id, location_id),
    )["n"]


def create(values, user_id):
    return run(
        "INSERT INTO item_report(title,description,reportDate,userID,locationID) "
        "VALUES (?,?,?,?,?)",
        (values["title"], values["description"], values["reportDate"], user_id, values["locationID"]),
    )[0]


def update(item_id, user_id, values):
    run(
        "UPDATE item_report SET title=?,description=?,reportDate=?,locationID=? "
        "WHERE itemID=? AND userID=?",
        (values["title"], values["description"], values["reportDate"], values["locationID"], item_id, user_id),
    )


def replace_categories(item_id, category_ids):
    """Replace associations within the caller's report-save transaction."""
    run("DELETE FROM belongsTo WHERE itemID=?", (item_id,))
    for category_id in category_ids:
        run("INSERT INTO belongsTo(itemID,categoryID) VALUES (?,?)", (item_id, category_id))


def images_for_report(item_id):
    return all_rows("SELECT * FROM images WHERE itemID=? ORDER BY uploadedAt,imageID", (item_id,))


def image_count(item_id):
    return one("SELECT COUNT(*) AS n FROM images WHERE itemID=?", (item_id,))["n"]


def get_image(item_id, image_id):
    return one("SELECT * FROM images WHERE imageID=? AND itemID=?", (image_id, item_id))


def add_image(item_id, image_url):
    run("INSERT INTO images(imageURL,itemID) VALUES (?,?)", (image_url, item_id))


def delete_report(item_id, user_id):
    run("DELETE FROM item_report WHERE itemID=? AND userID=?", (item_id, user_id))


def delete_image(item_id, image_id):
    run("DELETE FROM images WHERE imageID=? AND itemID=?", (image_id, item_id))


def listing(filters, page):
    clauses,params = [],[]
    if filters["q"]:
        pattern = "%"+filters["q"].replace("!","!!").replace("%","!%").replace("_","!_")+"%"
        clauses.append("(r.title LIKE ? ESCAPE '!' OR r.description LIKE ? ESCAPE '!')")
        params.extend([pattern,pattern])
    if filters["category_id"]:
        clauses.append("EXISTS (SELECT 1 FROM belongsTo b WHERE b.itemID=r.itemID AND b.categoryID=?)")
        params.append(filters["category_id"])
    if filters["location_id"]:
        clauses.append("r.locationID=?")
        params.append(filters["location_id"])
    for key,op in [("date_from",">="),("date_to","<=")]:
        if filters[key]:
            clauses.append(f"r.reportDate {op} ?")
            params.append(filters[key])
    if filters["status"]:
        clauses.append(("NOT " if filters["status"] == "open" else "")+MATCHED)
    where = " WHERE "+" AND ".join(clauses) if clauses else ""
    total = one("SELECT COUNT(*) AS n FROM item_report r"+where,params)["n"]
    pages = max(1,(total+11)//12)
    page = min(page,pages)
    direction = "ASC" if filters["sort"] == "oldest" else "DESC"
    reports = all_rows(BASE+where+f" ORDER BY r.reportDate {direction},r.itemID {direction} LIMIT ? OFFSET ?",params+[12,(page-1)*12])
    return enrich(reports),total,page,pages
