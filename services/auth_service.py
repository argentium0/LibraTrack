"""Secure Authentication, Password Hashing, Profile Management, and RBAC for LibraTrack."""

from datetime import datetime
from functools import wraps
import re

from bson import ObjectId
from flask import flash, g, redirect, request, session, url_for
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError, WriteError
from werkzeug.security import check_password_hash, generate_password_hash

from db.connection import get_db


def _to_oid(value: str | ObjectId) -> ObjectId:
    if isinstance(value, ObjectId):
        return value
    return ObjectId(str(value))


def validate_password_strength(password: str) -> None:
    """Enforce baseline password complexity for both admin and student accounts."""
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        raise ValueError("Password must include at least one letter and one number.")


def _serialize_admin(doc: dict | None) -> dict | None:
    if not doc:
        return None
    return {
        "_id": doc["_id"],
        "id": str(doc["_id"]),
        "name": doc.get("name", "Administrator"),
        "email": doc.get("email", ""),
        "title": doc.get("title", "Library Administrator"),
        "phone": doc.get("phone", ""),
        "bio": doc.get("bio", ""),
        "role": "admin",
    }


def _serialize_student(doc: dict | None) -> dict | None:
    if not doc:
        return None
    return {
        "_id": doc["_id"],
        "id": str(doc["_id"]),
        "name": doc.get("name", "Reader"),
        "registrationNo": doc.get("registrationNo", ""),
        "email": doc.get("email", ""),
        "department": doc.get("department", ""),
        "phone": doc.get("phone", ""),
        "bio": doc.get("bio", ""),
        "role": "student",
    }


# ---------------------------------------------------------------------------
# Admin Auth & Profile
# ---------------------------------------------------------------------------

def authenticate_admin(email: str, password: str, db: Database | None = None) -> dict:
    database = db if db is not None else get_db()
    clean_email = email.strip().lower()
    if not clean_email or not password:
        raise ValueError("Please enter both email and password.")

    admin = database.admins.find_one({"email": clean_email})
    if not admin or not check_password_hash(admin.get("passwordHash", ""), password):
        raise ValueError("Invalid administrator email or password.")
    return _serialize_admin(admin)


def get_admin_by_id(admin_id: str | ObjectId, db: Database | None = None) -> dict | None:
    database = db if db is not None else get_db()
    try:
        doc = database.admins.find_one({"_id": _to_oid(admin_id)})
    except Exception:
        return None
    return _serialize_admin(doc)


def update_admin_profile(
    admin_id: str | ObjectId,
    name: str,
    email: str,
    title: str = "",
    phone: str = "",
    bio: str = "",
    db: Database | None = None,
) -> dict:
    database = db if db is not None else get_db()
    oid = _to_oid(admin_id)
    update_fields = {
        "name": name.strip(),
        "email": email.strip().lower(),
        "title": title.strip(),
        "phone": phone.strip(),
        "bio": bio.strip(),
    }
    if not update_fields["name"] or not update_fields["email"]:
        raise ValueError("Name and email are required.")
    try:
        database.admins.update_one({"_id": oid}, {"$set": update_fields})
        return get_admin_by_id(oid, database)
    except DuplicateKeyError as exc:
        raise ValueError(f"Email '{update_fields['email']}' is already in use.") from exc
    except WriteError as exc:
        raise ValueError(f"Invalid profile data: {exc.details.get('errmsg', str(exc))}") from exc


def change_admin_password(
    admin_id: str | ObjectId,
    current_password: str,
    new_password: str,
    db: Database | None = None,
) -> None:
    database = db if db is not None else get_db()
    oid = _to_oid(admin_id)
    admin = database.admins.find_one({"_id": oid})
    if not admin:
        raise ValueError("Administrator account not found.")
    if not check_password_hash(admin.get("passwordHash", ""), current_password):
        raise ValueError("Current password is incorrect.")
    validate_password_strength(new_password)
    database.admins.update_one(
        {"_id": oid}, {"$set": {"passwordHash": generate_password_hash(new_password)}}
    )


# ---------------------------------------------------------------------------
# Student / Borrower Auth & Profile
# ---------------------------------------------------------------------------

def authenticate_student(identifier: str, password: str, db: Database | None = None) -> dict:
    """Authenticate a borrower via email OR registration number + password."""
    database = db if db is not None else get_db()
    raw = identifier.strip()
    if not raw or not password:
        raise ValueError("Please enter your email or member ID and password.")

    member = database.members.find_one(
        {"$or": [{"email": raw.lower()}, {"registrationNo": raw.upper()}]}
    )
    if not member or not member.get("passwordHash"):
        raise ValueError("Invalid credentials. Please check your email/ID and password.")
    if not check_password_hash(member["passwordHash"], password):
        raise ValueError("Invalid credentials. Please check your email/ID and password.")
    return _serialize_student(member)


def register_student(
    name: str,
    registration_no: str,
    email: str,
    password: str,
    department: str = "",
    phone: str = "",
    db: Database | None = None,
) -> dict:
    database = db if db is not None else get_db()
    validate_password_strength(password)

    doc = {
        "name": name.strip(),
        "registrationNo": registration_no.strip().upper(),
        "email": email.strip().lower(),
        "department": department.strip(),
        "phone": phone.strip(),
        "passwordHash": generate_password_hash(password),
        "role": "student",
        "bio": "",
    }
    if not doc["name"] or not doc["registrationNo"] or not doc["email"]:
        raise ValueError("Full name, registration ID, and email are required.")

    try:
        res = database.members.insert_one(doc)
        doc["_id"] = res.inserted_id
        return _serialize_student(doc)
    except DuplicateKeyError as exc:
        msg = str(exc)
        if "registrationNo" in msg:
            raise ValueError(
                f"Member ID '{doc['registrationNo']}' is already registered."
            ) from exc
        if "email" in msg:
            raise ValueError(f"Email '{doc['email']}' is already registered.") from exc
        raise ValueError("An account with these details already exists.") from exc
    except WriteError as exc:
        raise ValueError(f"Please check your details: {exc.details.get('errmsg', str(exc))}") from exc


def get_student_by_id(member_id: str | ObjectId, db: Database | None = None) -> dict | None:
    database = db if db is not None else get_db()
    try:
        doc = database.members.find_one({"_id": _to_oid(member_id)})
    except Exception:
        return None
    return _serialize_student(doc)


def update_student_profile(
    member_id: str | ObjectId,
    name: str,
    email: str,
    department: str = "",
    phone: str = "",
    bio: str = "",
    db: Database | None = None,
) -> dict:
    database = db if db is not None else get_db()
    oid = _to_oid(member_id)
    update_fields = {
        "name": name.strip(),
        "email": email.strip().lower(),
        "department": department.strip(),
        "phone": phone.strip(),
        "bio": bio.strip(),
    }
    if not update_fields["name"] or not update_fields["email"]:
        raise ValueError("Name and email are required.")
    try:
        database.members.update_one({"_id": oid}, {"$set": update_fields})
        return get_student_by_id(oid, database)
    except DuplicateKeyError as exc:
        raise ValueError(f"Email '{update_fields['email']}' is already registered.") from exc
    except WriteError as exc:
        raise ValueError(f"Invalid profile details: {exc.details.get('errmsg', str(exc))}") from exc


def change_student_password(
    member_id: str | ObjectId,
    current_password: str,
    new_password: str,
    db: Database | None = None,
) -> None:
    database = db if db is not None else get_db()
    oid = _to_oid(member_id)
    member = database.members.find_one({"_id": oid})
    if not member:
        raise ValueError("Member account not found.")
    if not check_password_hash(member.get("passwordHash", ""), current_password):
        raise ValueError("Current password is incorrect.")
    validate_password_strength(new_password)
    database.members.update_one(
        {"_id": oid}, {"$set": {"passwordHash": generate_password_hash(new_password)}}
    )


# ---------------------------------------------------------------------------
# Session Helpers & RBAC Decorators
# ---------------------------------------------------------------------------

def login_user_session(user: dict, remember: bool = False) -> None:
    session.clear()
    session["user_id"] = user["id"]
    session["role"] = user["role"]
    session.permanent = bool(remember)


def logout_user_session() -> None:
    session.clear()


def load_current_user() -> dict | None:
    """Resolve the active user from the signed Flask session (cached per request on g)."""
    if hasattr(g, "_current_user_loaded"):
        return g.current_user

    user_id = session.get("user_id")
    role = session.get("role")
    user = None

    if user_id and role == "admin":
        user = get_admin_by_id(user_id)
    elif user_id and role == "student":
        user = get_student_by_id(user_id)

    if user_id and user is None:
        session.clear()

    g.current_user = user
    g._current_user_loaded = True
    return user


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if load_current_user() is None:
            flash("Please sign in to continue.", "danger")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = load_current_user()
        if user is None:
            flash("Administrator sign-in is required to access that page.", "danger")
            return redirect(url_for("auth.admin_login", next=request.path))
        if user["role"] != "admin":
            flash("That workspace is restricted to library administrators.", "danger")
            return redirect(url_for("student.dashboard"))
        return view(*args, **kwargs)

    return wrapped


def student_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = load_current_user()
        if user is None:
            flash("Please sign in to access your reader portal.", "danger")
            return redirect(url_for("auth.login", next=request.path))
        if user["role"] != "student":
            return redirect(url_for("dashboard.index"))
        return view(*args, **kwargs)

    return wrapped
