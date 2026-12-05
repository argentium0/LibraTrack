"""Authentication and Profile Settings routes for both Student/Borrower and Admin variants."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from services.auth_service import (
    authenticate_admin,
    authenticate_student,
    change_admin_password,
    change_student_password,
    load_current_user,
    login_required,
    login_user_session,
    logout_user_session,
    register_student,
    update_admin_profile,
    update_student_profile,
)
from services.member_service import get_member_borrow_history
from services.report_service import get_dashboard_stats

auth_bp = Blueprint("auth", __name__)


def _safe_next_url(candidate: str | None, fallback_endpoint: str) -> str:
    if candidate and candidate.startswith("/") and not candidate.startswith("//"):
        return candidate
    return url_for(fallback_endpoint)


# ---------------------------------------------------------------------------
# Student / Borrower Login & Registration
# ---------------------------------------------------------------------------

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    current = load_current_user()
    if current:
        return redirect(
            url_for("dashboard.index") if current["role"] == "admin" else url_for("student.dashboard")
        )

    if request.method == "POST":
        identifier = request.form.get("identifier", "")
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "1"
        try:
            user = authenticate_student(identifier, password)
            login_user_session(user, remember=remember)
            flash(f"Welcome back, {user['name']}!", "success")
            return redirect(_safe_next_url(request.args.get("next"), "student.dashboard"))
        except ValueError as exc:
            flash(str(exc), "danger")

    return render_template("auth_login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    current = load_current_user()
    if current:
        return redirect(
            url_for("dashboard.index") if current["role"] == "admin" else url_for("student.dashboard")
        )

    form_data = {}
    if request.method == "POST":
        form_data = {
            "name": request.form.get("name", ""),
            "registrationNo": request.form.get("registrationNo", ""),
            "email": request.form.get("email", ""),
            "department": request.form.get("department", ""),
            "phone": request.form.get("phone", ""),
        }
        password = request.form.get("password", "")
        confirm = request.form.get("confirmPassword", "")

        if password != confirm:
            flash("Passwords do not match. Please try again.", "danger")
        else:
            try:
                user = register_student(
                    name=form_data["name"],
                    registration_no=form_data["registrationNo"],
                    email=form_data["email"],
                    password=password,
                    department=form_data["department"],
                    phone=form_data["phone"],
                )
                login_user_session(user, remember=True)
                flash(f"Welcome to LibraTrack, {user['name']}! Your reader pass is active.", "success")
                return redirect(url_for("student.dashboard"))
            except ValueError as exc:
                flash(str(exc), "danger")

    return render_template("auth_register.html", form_data=form_data)


# ---------------------------------------------------------------------------
# Administrator Login
# ---------------------------------------------------------------------------

@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    current = load_current_user()
    if current:
        if current["role"] == "admin":
            return redirect(url_for("dashboard.index"))
        flash("Please sign out of your reader account before signing in as an administrator.", "danger")
        return redirect(url_for("student.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "1"
        try:
            admin = authenticate_admin(email, password)
            login_user_session(admin, remember=remember)
            flash(f"Signed in as {admin['name']} (Administrator).", "success")
            return redirect(_safe_next_url(request.args.get("next"), "dashboard.index"))
        except ValueError as exc:
            flash(str(exc), "danger")

    return render_template("auth_admin_login.html")


@auth_bp.route("/logout", methods=["POST", "GET"])
def logout():
    was_admin = (load_current_user() or {}).get("role") == "admin"
    logout_user_session()
    flash("You have been signed out safely.", "success")
    return redirect(url_for("auth.admin_login") if was_admin else url_for("auth.login"))


# ---------------------------------------------------------------------------
# Profile & Security Settings (Admin & Student / Borrower)
# ---------------------------------------------------------------------------

@auth_bp.route("/profile")
@login_required
def profile():
    user = load_current_user()
    if user["role"] == "admin":
        stats = get_dashboard_stats()
        return render_template("profile.html", user=user, stats=stats, loan_summary=None)

    history = get_member_borrow_history(user["id"])
    loan_summary = {
        "total": len(history),
        "active": sum(1 for r in history if r.get("status") == "Issued"),
        "returned": sum(1 for r in history if r.get("status") == "Returned"),
    }
    return render_template("profile.html", user=user, stats=None, loan_summary=loan_summary)


@auth_bp.route("/profile/update", methods=["POST"])
@login_required
def update_profile_route():
    user = load_current_user()
    try:
        if user["role"] == "admin":
            update_admin_profile(
                admin_id=user["id"],
                name=request.form.get("name", ""),
                email=request.form.get("email", ""),
                title=request.form.get("title", ""),
                phone=request.form.get("phone", ""),
                bio=request.form.get("bio", ""),
            )
        else:
            update_student_profile(
                member_id=user["id"],
                name=request.form.get("name", ""),
                email=request.form.get("email", ""),
                department=request.form.get("department", ""),
                phone=request.form.get("phone", ""),
                bio=request.form.get("bio", ""),
            )
        flash("Your profile settings have been updated.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("auth.profile"))


@auth_bp.route("/profile/password", methods=["POST"])
@login_required
def change_password_route():
    user = load_current_user()
    current_pw = request.form.get("currentPassword", "")
    new_pw = request.form.get("newPassword", "")
    confirm_pw = request.form.get("confirmPassword", "")

    if new_pw != confirm_pw:
        flash("New passwords do not match.", "danger")
        return redirect(url_for("auth.profile"))

    try:
        if user["role"] == "admin":
            change_admin_password(user["id"], current_pw, new_pw)
        else:
            change_student_password(user["id"], current_pw, new_pw)
        flash("Password updated securely.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("auth.profile"))
