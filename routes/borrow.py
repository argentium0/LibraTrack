"""Book Issue & Return routes."""

from datetime import datetime, timedelta
from flask import Blueprint, flash, redirect, render_template, request, url_for

from config import Config
from services.auth_service import admin_required
from services.book_service import list_books
from services.borrow_service import issue_book, list_borrow_records, return_book
from services.member_service import list_members

borrow_bp = Blueprint("borrow", __name__)


@borrow_bp.route("/borrow")
@admin_required
def borrow_view():
    status_filter = request.args.get("status", "Issued")
    if status_filter not in ("Issued", "Returned", "all"):
        status_filter = "Issued"

    records = list_borrow_records(status_filter=status_filter)
    members = list_members()
    available_books = list_books(available_only=True)

    today = datetime.now()
    default_issue_date = today.strftime("%Y-%m-%d")
    default_due_date = (today + timedelta(days=Config.DEFAULT_LOAN_DAYS)).strftime("%Y-%m-%d")

    return render_template(
        "borrow.html",
        records=records,
        members=members,
        available_books=available_books,
        status_filter=status_filter,
        default_issue_date=default_issue_date,
        default_due_date=default_due_date,
    )


@borrow_bp.route("/borrow/issue", methods=["POST"])
@admin_required
def issue_route():
    member_id = request.form.get("memberId", "").strip()
    book_id = request.form.get("bookId", "").strip()
    issue_str = request.form.get("issueDate", "").strip()
    due_str = request.form.get("dueDate", "").strip()

    try:
        issue_dt = datetime.fromisoformat(issue_str) if issue_str else datetime.now()
        due_dt = (
            datetime.fromisoformat(due_str)
            if due_str
            else issue_dt + timedelta(days=Config.DEFAULT_LOAN_DAYS)
        )
        result = issue_book(
            member_id=member_id,
            book_id=book_id,
            issue_date=issue_dt,
            due_date=due_dt,
        )
        flash(
            f"Issued '{result['bookTitle']}' to {result['memberName']} "
            f"({result['remainingCopies']} copies remaining).",
            "success",
        )
    except Exception as exc:
        flash(str(exc), "danger")

    return redirect(url_for("borrow.borrow_view", status="Issued"))


@borrow_bp.route("/borrow/<record_id>/return", methods=["POST"])
@admin_required
def return_route(record_id: str):
    try:
        result = return_book(record_id=record_id)
        flash(
            f"Returned '{result['bookTitle']}' "
            f"({result['availableCopies']} copies now available).",
            "success",
        )
    except Exception as exc:
        flash(str(exc), "danger")

    return redirect(url_for("borrow.borrow_view", status=request.args.get("status", "Issued")))
