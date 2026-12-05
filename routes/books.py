"""Book and Category management routes."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from services.auth_service import admin_required
from services.book_service import (
    create_book,
    create_category,
    delete_book,
    delete_category,
    list_books,
    list_categories,
    update_book,
)

books_bp = Blueprint("books", __name__)


@books_bp.route("/books")
@admin_required
def list_view():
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
    return render_template(
        "books.html",
        books=books,
        categories=categories,
        search=search,
        selected_category=category_id,
        available_only=available_only,
    )


@books_bp.route("/books/add", methods=["POST"])
@admin_required
def add_book_route():
    try:
        total = int(request.form.get("totalCopies", 1))
        create_book(
            title=request.form.get("title", ""),
            author=request.form.get("author", ""),
            isbn=request.form.get("ISBN", ""),
            category_id=request.form.get("categoryId", ""),
            total_copies=total,
        )
        flash("Book added successfully.", "success")
    except (ValueError, TypeError) as exc:
        flash(str(exc), "danger")
    return redirect(url_for("books.list_view"))


@books_bp.route("/books/<book_id>/edit", methods=["POST"])
@admin_required
def edit_book_route(book_id: str):
    try:
        total = int(request.form.get("totalCopies", 1))
        update_book(
            book_id=book_id,
            title=request.form.get("title", ""),
            author=request.form.get("author", ""),
            isbn=request.form.get("ISBN", ""),
            category_id=request.form.get("categoryId", ""),
            total_copies=total,
        )
        flash("Book updated successfully.", "success")
    except (ValueError, TypeError) as exc:
        flash(str(exc), "danger")
    return redirect(url_for("books.list_view"))


@books_bp.route("/books/<book_id>/delete", methods=["POST"])
@admin_required
def delete_book_route(book_id: str):
    try:
        delete_book(book_id)
        flash("Book deleted.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("books.list_view"))


@books_bp.route("/categories")
@admin_required
def categories_view():
    categories = list_categories()
    return render_template("categories.html", categories=categories)


@books_bp.route("/categories/add", methods=["POST"])
@admin_required
def add_category_route():
    try:
        create_category(
            name=request.form.get("name", ""),
            description=request.form.get("description", ""),
        )
        flash("Category added successfully.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("books.categories_view"))


@books_bp.route("/categories/<category_id>/delete", methods=["POST"])
@admin_required
def delete_category_route(category_id: str):
    try:
        delete_category(category_id)
        flash("Category deleted.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("books.categories_view"))
