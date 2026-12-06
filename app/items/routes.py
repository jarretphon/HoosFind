"""Report browsing, forms, search and owner-only actions."""
from datetime import date

from flask import abort, flash, g, redirect, render_template, request, url_for

from . import bp, queries, services
from ..db import one
from ..security import login_required, safe_next


def get_report(item_id, owner=False):
    report = queries.get(item_id)
    if report is None:
        abort(404,"This report no longer exists.")
    if owner and report["userID"] != g.user["userID"]:
        abort(403,"Only the report creator can perform this action.")
    return report


@bp.get("/")
def index():
    filters = {k:request.args.get(k,"").strip() for k in ("q","category_id","location_id","date_from","date_to","status","sort")}
    filters["sort"] = filters["sort"] or "newest"
    try:
        if len(filters["q"])>200:
            raise ValueError("Search must be 200 characters or fewer.")
        for key in ("category_id","location_id"):
            if filters[key] and int(filters[key])<1:
                raise ValueError("Invalid filter.")
        for key in ("date_from","date_to"):
            if filters[key]:
                filters[key] = date.fromisoformat(filters[key]).isoformat()
        if filters["date_from"] and filters["date_to"] and filters["date_from"]>filters["date_to"]:
            raise ValueError("Start date must not be after end date.")
        if filters["status"] not in {"","open","matched"} or filters["sort"] not in {"newest","oldest"}:
            raise ValueError("Invalid status or sort order.")
        page = int(request.args.get("page",1))
        if page<1:
            raise ValueError("Page must be positive.")
    except ValueError as exc:
        abort(400,str(exc) or "Invalid search filters.")
    reports,total,page,pages = queries.listing(filters,page)
    return render_template("items/list.html",reports=reports,total=total,page=page,pages=pages,filters=filters,
                           categories=queries.categories(),locations=queries.locations(),
                           page_url=lambda n:url_for("items.index",**filters,page=n),results_url=request.full_path.rstrip("?"))


@bp.get("/<int:item_id>")
def detail(item_id):
    report = get_report(item_id)
    claim = one("SELECT * FROM claim WHERE itemID=? AND userID=?",(item_id,g.user["userID"])) if g.user else None
    return render_template("items/detail.html",report=report,my_claim=claim,
                           back_url=safe_next(request.args.get("back"),"items.index"))


def form_response(report=None,error=None,status=200):
    if request.method == "POST":
        values = request.form
        selected = request.form.getlist("categoryIDs")
    else:
        values = report or {"reportDate":date.today().isoformat()}
        selected = [str(c["categoryID"]) for c in report["categories"]] if report else []
    return render_template("items/form.html",report=report,values=values,selected=selected,error=error,
                           categories=queries.categories(),locations=queries.locations(),today=date.today().isoformat()),status


@bp.route("/new",methods=["GET","POST"])
@login_required
def create():
    if request.method == "POST":
        try:
            values = services.validate(request.form)
            item_id = services.save(values,request.files.getlist("photos"),g.user["userID"])
        except ValueError as exc:
            return form_response(error=str(exc),status=400)
        flash("Your found-item report is published.","success")
        return redirect(url_for("items.detail",item_id=item_id))
    return form_response()


@bp.route("/<int:item_id>/edit",methods=["GET","POST"])
@login_required
def edit(item_id):
    report = get_report(item_id,owner=True)
    if request.method == "POST":
        try:
            values = services.validate(request.form)
            services.save(values,request.files.getlist("photos"),g.user["userID"],item_id)
        except ValueError as exc:
            return form_response(report,str(exc),400)
        flash("Report updated.","success")
        return redirect(url_for("items.detail",item_id=item_id))
    return form_response(report)


@bp.route("/<int:item_id>/delete",methods=["GET","POST"])
@login_required
def delete(item_id):
    report = get_report(item_id,owner=True)
    if request.method == "POST":
        if request.form.get("confirm") != "delete":
            abort(400,"Confirm deletion before continuing.")
        services.delete_report(item_id,g.user["userID"])
        flash("Report and its associated claims were deleted.","success")
        return redirect(url_for("dashboard.index"))
    return render_template("items/delete.html",report=report)


@bp.post("/<int:item_id>/images/<int:image_id>/delete")
@login_required
def delete_image(item_id,image_id):
    services.delete_image(item_id,image_id,g.user["userID"])
    flash("Image removed.","success")
    return redirect(url_for("items.edit",item_id=item_id))
