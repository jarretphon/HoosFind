"""Personal report and claim overview."""
from flask import abort, g, render_template, request
from . import bp, queries
from ..security import login_required


@bp.get("/")
@login_required
def index():
    tab = request.args.get("tab","reports")
    if tab not in {"reports","submitted","received"}:
        abort(400,"Unknown dashboard tab.")
    rows = queries.reports(g.user["userID"]) if tab == "reports" else queries.claims(g.user["userID"],tab == "received")
    return render_template("dashboard/index.html",counts=queries.summary(g.user["userID"]),tab=tab,rows=rows)
