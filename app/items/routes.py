from datetime import date

from flask import abort, flash, g, redirect, render_template, request, url_for

from app.auth.routes import login_required
from app.db import transaction

from . import bp, queries
from .photos import MAX_PHOTOS, remove_photos, save_photos

REPORT_TYPES = ("LOST", "FOUND")
REPORT_STATUSES = ("OPEN", "CLAIMED", "RETURNED")


def parse_date(value):
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


@bp.get("/")
def browse():
    filters = {
        "q": request.args.get("q", "").strip()[:150],
        "type": request.args.get("type", ""),
        "category": request.args.get("category", type=int),
        "location": request.args.get("location", type=int),
        "status": request.args.get("status", ""),
        "from": parse_date(request.args.get("from", "")),
        "to": parse_date(request.args.get("to", "")),
        "sort": request.args.get("sort", "newest"),
    }
    if filters["type"] not in REPORT_TYPES:
        filters["type"] = ""
    if filters["status"] not in (*REPORT_STATUSES, "RESOLVED"):
        filters["status"] = ""
    return render_template(
        "items/browse.html",
        reports=queries.report_list(filters),
        filters=filters,
        categories=queries.categories(),
        locations=queries.locations(),
        report_types=REPORT_TYPES,
    )


def report_or_404(item_id):
    report = queries.get_report(item_id)
    if report is None:
        abort(404)
    return report


def owned_report_or_404(item_id):
    report = report_or_404(item_id)
    if report["userID"] != g.user["userID"]:
        abort(404)
    return report


@bp.get("/<int:item_id>")
def detail(item_id):
    report = report_or_404(item_id)
    return render_template(
        "items/detail.html",
        report=report,
        categories=queries.report_categories(item_id),
        photos=queries.photos(item_id),
        is_owner=g.user is not None and g.user["userID"] == report["userID"],
    )


@bp.route("/new", methods=("GET", "POST"))
@login_required
def create():
    return report_form()


@bp.route("/<int:item_id>/edit", methods=("GET", "POST"))
@login_required
def edit(item_id):
    return report_form(owned_report_or_404(item_id))


def report_form(report=None):
    user_id = g.user["userID"]
    item_id = report["itemID"] if report else None
    categories = queries.categories()
    locations = queries.locations()
    photos = queries.photos(item_id) if report else []
    fields = dict(report) if report else {"reportType": "LOST", "reportDate": date.today()}
    fields["category_ids"] = (
        {row["categoryID"] for row in queries.report_categories(item_id)} if report else set()
    )

    if request.method == "POST":
        fields = {
            "title": request.form.get("title", "").strip(),
            "description": request.form.get("description", "").strip(),
            "reportType": request.form.get("report_type", ""),
            "reportDate": request.form.get("report_date", ""),
            "locationID": request.form.get("location", type=int),
            "category_ids": set(request.form.getlist("categories", type=int)),
        }
        uploads = [file for file in request.files.getlist("photos") if file.filename]
        remove_ids = set(request.form.getlist("remove_photos", type=int))
        new_urls = []
        try:
            validate_report(fields, categories, locations)
            if len(uploads) > MAX_PHOTOS:
                raise ValueError("Add up to four photos per report.")
            save_photos(uploads, new_urls)
            item_id, removed_urls = save_report(item_id, user_id, fields, new_urls, remove_ids)
        except ValueError as exc:
            remove_photos(new_urls)
            flash(str(exc), "error")
        except Exception:
            remove_photos(new_urls)
            raise
        else:
            remove_photos(removed_urls)
            flash("Report saved." if report else "Report posted.", "success")
            return redirect(url_for("items.detail", item_id=item_id))

    return (
        render_template(
            "items/form.html",
            report=report,
            fields=fields,
            categories=categories,
            locations=locations,
            report_types=REPORT_TYPES,
            photos=photos,
        ),
        400 if request.method == "POST" else 200,
    )


def validate_report(fields, categories, locations):
    if not 1 <= len(fields["title"]) <= 150 or not 1 <= len(fields["description"]) <= 4000:
        raise ValueError("Enter a title and description within the field limits.")
    if fields["reportType"] not in REPORT_TYPES:
        raise ValueError("Choose lost or found.")
    report_date = parse_date(fields["reportDate"])
    if report_date is None or not date(1000, 1, 1) <= report_date <= date.today():
        raise ValueError("Enter a valid date on or before today.")
    if fields["locationID"] not in {row["locationID"] for row in locations}:
        raise ValueError("Choose a campus location.")
    if not fields["category_ids"] or not fields["category_ids"] <= {
        row["categoryID"] for row in categories
    }:
        raise ValueError("Choose at least one category.")


def save_report(item_id, user_id, fields, new_urls, remove_ids):
    columns = (
        fields["title"], fields["description"], fields["reportDate"],
        fields["reportType"], fields["locationID"],
    )
    removed = []
    with transaction() as cursor:
        if item_id is None:
            cursor.execute(
                """
                INSERT INTO item_report (title, description, reportDate, reportType, locationID, userID)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (*columns, user_id),
            )
            item_id = cursor.lastrowid
        else:
            previous = queries.lock_owned_report(cursor, item_id, user_id)
            if previous is None:
                abort(404)
            if previous["reportType"] != fields["reportType"]:
                cursor.execute("SELECT 1 FROM claim WHERE itemID = %s LIMIT 1", (item_id,))
                if cursor.fetchone() or previous["status"] != "OPEN":
                    raise ValueError("The report type is fixed once a claim is submitted or the report is closed.")
            existing = queries.photos(item_id)
            removed = [photo for photo in existing if photo["imageID"] in remove_ids]
            if len(existing) - len(removed) + len(new_urls) > MAX_PHOTOS:
                raise ValueError("Keep up to four photos per report.")
            cursor.execute(
                """
                UPDATE item_report
                SET title = %s, description = %s, reportDate = %s, reportType = %s, locationID = %s
                WHERE itemID = %s AND userID = %s
                """,
                (*columns, item_id, user_id),
            )
            if removed:
                cursor.executemany(
                    "DELETE FROM images WHERE imageID = %s AND itemID = %s",
                    [(photo["imageID"], item_id) for photo in removed],
                )

        queries.replace_categories(cursor, item_id, sorted(fields["category_ids"]))
        if new_urls:
            cursor.executemany(
                "INSERT INTO images (imageURL, itemID) VALUES (%s, %s)",
                [(url, item_id) for url in new_urls],
            )

    return item_id, [photo["imageURL"] for photo in removed]


@bp.route("/<int:item_id>/delete", methods=("GET", "POST"))
@login_required
def delete(item_id):
    report = owned_report_or_404(item_id)
    if request.method == "GET":
        return render_template("items/delete.html", report=report)

    with transaction() as cursor:
        if queries.lock_owned_report(cursor, item_id, g.user["userID"]) is None:
            abort(404)
        photos = queries.photos(item_id)
        cursor.execute("DELETE FROM item_report WHERE itemID = %s AND userID = %s", (item_id, g.user["userID"]))
    remove_photos(photo["imageURL"] for photo in photos)
    flash("Report deleted.", "success")
    return redirect(url_for("dashboard.index"))


@bp.post("/<int:item_id>/return")
@login_required
def mark_returned(item_id):
    owned_report_or_404(item_id)
    with transaction() as cursor:
        cursor.execute(
            """
            UPDATE item_report SET status = 'RETURNED'
            WHERE itemID = %s AND userID = %s
              AND (status = 'CLAIMED' OR (status = 'OPEN' AND reportType = 'LOST'))
            """,
            (item_id, g.user["userID"]),
        )
        changed = cursor.rowcount == 1
    if changed:
        flash("Item marked returned.", "success")
    else:
        flash("This report cannot be marked returned from its current status.", "error")
    return redirect(url_for("items.detail", item_id=item_id))
