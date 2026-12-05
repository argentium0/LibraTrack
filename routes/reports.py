"""MongoDB Aggregation Reports routes."""

import json
from flask import Blueprint, render_template
from services.auth_service import admin_required
from services.report_service import (
    PIPELINE_BORROWING_BY_DEPARTMENT,
    PIPELINE_CURRENTLY_ISSUED,
    PIPELINE_MONTHLY_SUMMARY,
    PIPELINE_MOST_BORROWED_BOOKS,
    report_borrowing_by_department,
    report_currently_issued,
    report_monthly_summary,
    report_most_borrowed_books,
)

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/reports")
@admin_required
def reports_view():
    return render_template(
        "reports.html",
        currently_issued=report_currently_issued(),
        most_borrowed=report_most_borrowed_books(),
        by_department=report_borrowing_by_department(),
        monthly_summary=report_monthly_summary(),
        pipelines={
            "currently_issued": json.dumps(PIPELINE_CURRENTLY_ISSUED, indent=2),
            "most_borrowed": json.dumps(PIPELINE_MOST_BORROWED_BOOKS, indent=2),
            "by_department": json.dumps(PIPELINE_BORROWING_BY_DEPARTMENT, indent=2),
            "monthly_summary": json.dumps(PIPELINE_MONTHLY_SUMMARY, indent=2),
        },
    )
