"""Automated pytest verification for LibraTrack Admin & Student/Borrower portals, RBAC, and DB flows."""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from db.connection import get_db
from db.seed_data import DEFAULT_ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD, DEFAULT_STUDENT_PASSWORD


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def _login_admin(client):
    return client.post(
        "/admin/login",
        data={"email": DEFAULT_ADMIN_EMAIL, "password": DEFAULT_ADMIN_PASSWORD},
        follow_redirects=True,
    )


def _login_student(client, identifier="abdul.ahad@cuiatd.edu.pk"):
    return client.post(
        "/login",
        data={"identifier": identifier, "password": DEFAULT_STUDENT_PASSWORD},
        follow_redirects=True,
    )


def test_public_auth_pages_render(client):
    for path in ["/login", "/register", "/admin/login"]:
        resp = client.get(path)
        assert resp.status_code == 200, f"GET {path} returned {resp.status_code}"


def test_unauthenticated_redirects(client):
    assert client.get("/").status_code == 302
    assert client.get("/books").status_code == 302
    assert client.get("/student/dashboard").status_code == 302
    assert client.get("/profile").status_code == 302


def test_admin_portal_access_and_issue_return(client):
    resp = _login_admin(client)
    assert resp.status_code == 200

    for path in ["/", "/books", "/categories", "/members", "/borrow", "/reports", "/profile"]:
        r = client.get(path)
        assert r.status_code == 200, f"Admin GET {path} returned {r.status_code}"

    # Admin search returns both books and members
    s = client.get("/api/search?q=Abdul")
    assert s.status_code == 200
    assert s.get_json()["role"] == "admin"
    assert len(s.get_json()["members"]) >= 1

    # Admin issue & return flow
    db = get_db()
    member = db.members.find_one({"registrationNo": "FA23-BCS-005"})
    book = db.books.find_one({"ISBN": "978-0078022159"})
    initial_avail = book["availableCopies"]

    r_issue = client.post(
        "/borrow/issue",
        data={
            "memberId": str(member["_id"]),
            "bookId": str(book["_id"]),
            "issueDate": "2026-12-05",
            "dueDate": "2026-12-19",
        },
        follow_redirects=True,
    )
    assert r_issue.status_code == 200
    assert b"Issued" in r_issue.data
    assert db.books.find_one({"_id": book["_id"]})["availableCopies"] == initial_avail - 1

    rec = db.borrowRecords.find_one(
        {"memberId": member["_id"], "bookId": book["_id"], "status": "Issued"},
        sort=[("_id", -1)],
    )
    r_ret = client.post(f"/borrow/{rec['_id']}/return", follow_redirects=True)
    assert r_ret.status_code == 200
    assert b"Returned" in r_ret.data
    assert db.books.find_one({"_id": book["_id"]})["availableCopies"] == initial_avail
    db.borrowRecords.delete_one({"_id": rec["_id"]})


def test_student_portal_rbac_and_self_borrow_return(client):
    resp = _login_student(client, identifier="FA23-BCS-005")
    assert resp.status_code == 200

    # Student can access all borrower portal pages and profile
    for path in ["/student/dashboard", "/student/catalog", "/student/loans", "/profile"]:
        r = client.get(path)
        assert r.status_code == 200, f"Student GET {path} returned {r.status_code}"

    # Student is BLOCKED from Admin routes
    for admin_path in ["/books", "/categories", "/members", "/borrow", "/reports"]:
        r = client.get(admin_path)
        assert r.status_code == 302, f"Student should be redirected from {admin_path}"
        assert "/student/dashboard" in r.headers["Location"]

    # Student search API never leaks other members
    s = client.get("/api/search?q=MongoDB")
    assert s.status_code == 200
    payload = s.get_json()
    assert payload["role"] == "student"
    assert payload["members"] == []
    assert len(payload["books"]) >= 1

    # Student self-borrow & self-return round trip
    db = get_db()
    book = db.books.find_one({"ISBN": "978-0078022159"})
    initial_avail = book["availableCopies"]
    r_borrow = client.post(f"/student/borrow/{book['_id']}", follow_redirects=True)
    assert r_borrow.status_code == 200
    assert db.books.find_one({"_id": book["_id"]})["availableCopies"] == initial_avail - 1

    member = db.members.find_one({"registrationNo": "FA23-BCS-005"})
    rec = db.borrowRecords.find_one(
        {"memberId": member["_id"], "bookId": book["_id"], "status": "Issued"},
        sort=[("_id", -1)],
    )
    r_ret = client.post(f"/student/return/{rec['_id']}", follow_redirects=True)
    assert r_ret.status_code == 200
    assert db.books.find_one({"_id": book["_id"]})["availableCopies"] == initial_avail
    db.borrowRecords.delete_one({"_id": rec["_id"]})


def test_student_registration_and_profile_update(client):
    db = get_db()
    test_reg = "FA23-TEST-777"
    test_email = "test.reader777@example.com"
    db.members.delete_one({"registrationNo": test_reg})

    try:
        r_reg = client.post(
            "/register",
            data={
                "name": "Test Reader",
                "registrationNo": test_reg,
                "email": test_email,
                "department": "Computer Science",
                "phone": "0300-7777777",
                "password": "ReaderPass99",
                "confirmPassword": "ReaderPass99",
            },
            follow_redirects=True,
        )
        assert r_reg.status_code == 200
        assert b"Test Reader" in r_reg.data

        # Update own profile bio
        r_prof = client.post(
            "/profile/update",
            data={
                "name": "Test Reader Updated",
                "email": test_email,
                "department": "Software Engineering",
                "phone": "0300-7777778",
                "bio": "Avid systems reader.",
            },
            follow_redirects=True,
        )
        assert r_prof.status_code == 200
        doc = db.members.find_one({"registrationNo": test_reg})
        assert doc["name"] == "Test Reader Updated"
        assert doc["bio"] == "Avid systems reader."
    finally:
        db.members.delete_one({"registrationNo": test_reg})
