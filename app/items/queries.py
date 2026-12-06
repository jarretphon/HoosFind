"""Report retrieval without row multiplication from image/category joins."""
from ..db import all_rows, one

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
