"""Student / Borrower Portal routes (Catalog Availability, Self-Borrow, Loans & History)."""

from datetime import datetime, timedelta
from flask import Blueprint, flash, redirect, render_template, request, url_for

from config import Config
from services.auth_service import load_current_user, student_required
from services.book_service import list_books, list_categories
from services.borrow_service import issue_book, return_book
from services.member_service import get_member_borrow_history
from db.connection import get_db

student_bp = Blueprint("student", __name__, url_prefix="/student")


@student_bp.route("/")
@student_bp.route("/dashboard")
@student_required
def dashboard():
    user = load_current_user()
    history = get_member_borrow_history(user["id"])
    active_loans = [r for r in history if r.get("status") == "Issued"]
    returned_loans = [r for r in history if r.get("status") == "Returned"]

    now = datetime.now()
    due_soon = [
        r for r in active_loans
        if r.get("dueDate") and (r["dueDate"] - now).days <= 5
    ]

    all_books = list_books()
    available_books = [b for b in all_books if b["availableCopies"] > 0]
    featured_books = available_books[:10]

    stats = {
        "activeLoans": len(active_loans),
        "returnedBooks": len(returned_loans),
        "dueSoon": len(due_soon),
        "availableCatalog": len(available_books),
        "totalCatalog": len(all_books),
    }

    return render_template(
        "student_dashboard.html",
        user=user,
        stats=stats,
        active_loans=active_loans,
        featured_books=featured_books,
    )


@student_bp.route("/catalog")
@student_required
def catalog():
    user = load_current_user()
    search = request.args.get("q", "").strip()
    category_id = request.args.get("category_id", "").strip()
    available_only = request.args.get("available_only") == "1"

    try:
        books = list_books(
            search=search,
            category_id=category_id,
            available_only=available_only,
        )
    except ValueError as exc:
        flash(str(exc), "danger")
        books = list_books()

    categories = list_categories()

    # Check which books this student currently has issued so UI can indicate "Currently Borrowed"
    history = get_member_borrow_history(user["id"])
    my_active_book_ids = {
        str(r["bookId"]) for r in history if r.get("status") == "Issued"
    }

    return render_template(
        "student_catalog.html",
        books=books,
        categories=categories,
        search=search,
        selected_category=category_id,
        available_only=available_only,
        my_active_book_ids=my_active_book_ids,
    )


@student_bp.route("/borrow/<book_id>", methods=["POST"])
@student_required
def borrow_book_route(book_id: str):
    user = load_current_user()
    try:
        days = int(request.form.get("loanDays", Config.DEFAULT_LOAN_DAYS))
        days = max(3, min(30, days))
    except (ValueError, TypeError):
        days = Config.DEFAULT_LOAN_DAYS

    # Prevent borrowing duplicate simultaneous copy of the exact same title
    db = get_db()
    existing_same = db.borrowRecords.count_documents(
        {"memberId": user["_id"], "bookId": book_id, "status": "Issued"}
    )
    try:
        from bson import ObjectId
        existing_same = db.borrowRecords.count_documents(
            {"memberId": user["_id"], "bookId": ObjectId(book_id), "status": "Issued"}
        )
    except Exception:
        pass

    if existing_same > 0:
        flash("You already have an active loan for this title.", "danger")
        return redirect(url_for("student.catalog"))

    try:
        now = datetime.now()
        result = issue_book(
            member_id=user["id"],
            book_id=book_id,
            issue_date=now,
            due_date=now + timedelta(days=days),
        )
        flash(
            f"Borrowed '{result['bookTitle']}' for {days} days. Happy reading!",
            "success",
        )
    except Exception as exc:
        flash(str(exc), "danger")

    return redirect(request.referrer or url_for("student.loans"))


@student_bp.route("/loans")
@student_required
def loans():
    user = load_current_user()
    status_filter = request.args.get("status", "Issued")
    if status_filter not in ("Issued", "Returned", "all"):
        status_filter = "Issued"

    history = get_member_borrow_history(user["id"])
    if status_filter == "all":
        filtered = history
    else:
        filtered = [r for r in history if r.get("status") == status_filter]

    counts = {
        "issued": sum(1 for r in history if r.get("status") == "Issued"),
        "returned": sum(1 for r in history if r.get("status") == "Returned"),
        "all": len(history),
    }

    return render_template(
        "student_loans.html",
        records=filtered,
        status_filter=status_filter,
        counts=counts,
    )


@student_bp.route("/return/<record_id>", methods=["POST"])
@student_required
def return_book_route(record_id: str):
    """Allow a student to return only their own active borrow record."""
    user = load_current_user()
    db = get_db()
    try:
        from bson import ObjectId
        rec = db.borrowRecords.find_one({"_id": ObjectId(record_id)})
    except Exception:
        rec = None

    if not rec or rec.get("memberId") != user["_id"]:
        flash("You can only return books issued to your own account.", "danger")
        return redirect(url_for("student.loans"))

    try:
        result = return_book(record_id=record_id)
        flash(f"Returned '{result['bookTitle']}'. Thank you!", "success")
    except Exception as exc:
        flash(str(exc), "danger")

    return redirect(request.referrer or url_for("student.loans"))
