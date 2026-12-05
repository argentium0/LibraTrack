"""Admin Dashboard routes and role-scoped Command Palette search API."""

from flask import Blueprint, jsonify, redirect, render_template, request, url_for
from services.auth_service import load_current_user, login_required
from services.book_service import list_books, list_categories
from services.member_service import list_members
from services.report_service import (
    get_dashboard_stats,
    report_borrowing_by_department,
    report_currently_issued,
)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    user = load_current_user()
    if user is None:
        return redirect(url_for("auth.login"))
    if user["role"] != "admin":
        return redirect(url_for("student.dashboard"))

    stats = get_dashboard_stats()
    active_loans = report_currently_issued()[:6]
    featured_books = list_books()[:10]
    dept_stats = report_borrowing_by_department()
    return render_template(
        "dashboard.html",
        stats=stats,
        active_loans=active_loans,
        featured_books=featured_books,
        dept_stats=dept_stats,
    )


@dashboard_bp.route("/api/search")
@login_required
def api_search():
    """Role-scoped live JSON endpoint powering the Ctrl+K Command Palette."""
    user = load_current_user()
    is_admin = user["role"] == "admin"

    q = request.args.get("q", "").strip()
    books = list_books(search=q)[:5] if q else list_books()[:4]
    categories = list_categories()
    if q:
        q_low = q.lower()
        categories = [c for c in categories if q_low in c["name"].lower()][:3]
    else:
        categories = categories[:3]

    # Only admins can search member directory records
    members = []
    if is_admin:
        raw_members = list_members(search=q)[:4] if q else list_members()[:3]
        members = [
            {
                "id": str(m["_id"]),
                "name": m["name"],
                "registrationNo": m["registrationNo"],
                "department": m.get("department", ""),
            }
            for m in raw_members
        ]

    return jsonify(
        {
            "role": user["role"],
            "books": [
                {
                    "id": str(b["_id"]),
                    "title": b["title"],
                    "author": b["author"],
                    "ISBN": b["ISBN"],
                    "category": b.get("category", ""),
                    "available": b["availableCopies"],
                    "total": b["totalCopies"],
                }
                for b in books
            ],
            "members": members,
            "categories": [
                {
                    "id": str(c["_id"]),
                    "name": c["name"],
                    "bookCount": c.get("bookCount", 0),
                }
                for c in categories
            ],
        }
    )
