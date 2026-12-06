from flask import g, render_template, request

from app.auth.routes import login_required

from . import bp, queries


@bp.get("/")
@login_required
def index():
    user_id = g.user["userID"]
    view = request.args.get("view", "reports")
    if view not in {"reports", "submitted", "received"}:
        view = "reports"
    reports = queries.my_reports(user_id)
    submitted = queries.submitted_claims(user_id)
    received = queries.received_claims(user_id)
    return render_template(
        "dashboard/index.html",
        view=view,
        reports=reports,
        submitted=submitted,
        received=received,
        open_count=sum(report["status"] == "OPEN" for report in reports),
        pending_count=sum(claim["claimStatus"] == "PENDING" for claim in received),
    )
