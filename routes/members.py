"""Library member management routes."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from services.auth_service import admin_required
from services.member_service import (
    create_member,
    delete_member,
    get_member,
    get_member_borrow_history,
    list_departments,
    list_members,
    update_member,
)

members_bp = Blueprint("members", __name__)


@members_bp.route("/members")
@admin_required
def list_view():
    search = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()
    members = list_members(search=search, department=department)
    departments = list_departments()
    return render_template(
        "members.html",
        members=members,
        departments=departments,
        search=search,
        selected_department=department,
    )


@members_bp.route("/members/add", methods=["POST"])
@admin_required
def add_member_route():
    try:
        create_member(
            name=request.form.get("name", ""),
            registration_no=request.form.get("registrationNo", ""),
            email=request.form.get("email", ""),
            department=request.form.get("department", ""),
            phone=request.form.get("phone", ""),
        )
        flash("Member registered successfully.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("members.list_view"))


@members_bp.route("/members/<member_id>")
@admin_required
def detail_view(member_id: str):
    try:
        member = get_member(member_id)
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("members.list_view"))

    if not member:
        flash("Member not found.", "warning")
        return redirect(url_for("members.list_view"))

    history = get_member_borrow_history(member_id)
    return render_template("member_detail.html", member=member, history=history)


@members_bp.route("/members/<member_id>/edit", methods=["POST"])
@admin_required
def edit_member_route(member_id: str):
    try:
        update_member(
            member_id=member_id,
            name=request.form.get("name", ""),
            registration_no=request.form.get("registrationNo", ""),
            email=request.form.get("email", ""),
            department=request.form.get("department", ""),
            phone=request.form.get("phone", ""),
        )
        flash("Member profile updated.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("members.detail_view", member_id=member_id))


@members_bp.route("/members/<member_id>/delete", methods=["POST"])
@admin_required
def delete_member_route(member_id: str):
    try:
        delete_member(member_id)
        flash("Member removed.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("members.detail_view", member_id=member_id))
    return redirect(url_for("members.list_view"))
