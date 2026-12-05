"""Library member management services backed by PyMongo."""

import re
from bson import ObjectId
from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError, WriteError
from werkzeug.security import generate_password_hash

from db.connection import get_db


def _to_object_id(value: str | ObjectId, label: str = "ID") -> ObjectId:
    if isinstance(value, ObjectId):
        return value
    try:
        return ObjectId(str(value))
    except Exception as exc:
        raise ValueError(f"Invalid {label}: {value}") from exc


def list_members(search: str = "", department: str = "", db: Database | None = None) -> list[dict]:
    database = db if db is not None else get_db()
    query: dict = {}

    if department.strip():
        query["department"] = department.strip()

    clean_search = search.strip()
    if clean_search:
        escaped = re.escape(clean_search)
        query["$or"] = [
            {"registrationNo": clean_search},
            {"registrationNo": {"$regex": escaped, "$options": "i"}},
            {"email": {"$regex": escaped, "$options": "i"}},
            {"name": {"$regex": escaped, "$options": "i"}},
        ]

    members = list(database.members.find(query).sort("name", ASCENDING))

    # Attach active borrow counts using the { memberId: 1, status: 1 } compound index
    active_counts = {
        row["_id"]: row["count"]
        for row in database.borrowRecords.aggregate(
            [
                {"$match": {"status": "Issued"}},
                {"$group": {"_id": "$memberId", "count": {"$sum": 1}}},
            ]
        )
    }
    for member in members:
        member["activeBorrows"] = active_counts.get(member["_id"], 0)

    return members


def list_departments(db: Database | None = None) -> list[str]:
    database = db if db is not None else get_db()
    depts = [d for d in database.members.distinct("department") if d]
    return sorted(depts)


def get_member(member_id: str | ObjectId, db: Database | None = None) -> dict | None:
    database = db if db is not None else get_db()
    oid = _to_object_id(member_id, "member ID")
    return database.members.find_one({"_id": oid})


def get_member_borrow_history(member_id: str | ObjectId, db: Database | None = None) -> list[dict]:
    database = db if db is not None else get_db()
    oid = _to_object_id(member_id, "member ID")
    pipeline = [
        {"$match": {"memberId": oid}},
        {"$sort": {"issueDate": DESCENDING}},
        {
            "$lookup": {
                "from": "books",
                "localField": "bookId",
                "foreignField": "_id",
                "as": "book",
            }
        },
        {"$unwind": {"path": "$book", "preserveNullAndEmptyArrays": True}},
    ]
    return list(database.borrowRecords.aggregate(pipeline))


def create_member(
    name: str,
    registration_no: str,
    email: str,
    department: str = "",
    phone: str = "",
    db: Database | None = None,
) -> dict:
    database = db if db is not None else get_db()
    doc = {
        "name": name.strip(),
        "registrationNo": registration_no.strip().upper(),
        "email": email.strip().lower(),
        "department": department.strip(),
        "phone": phone.strip(),
        "passwordHash": generate_password_hash("Student@123"),
        "role": "student",
        "bio": "",
    }
    try:
        res = database.members.insert_one(doc)
        doc["_id"] = res.inserted_id
        return doc
    except DuplicateKeyError as exc:
        msg = str(exc)
        if "registrationNo" in msg:
            raise ValueError(
                f"Registration number '{doc['registrationNo']}' is already registered."
            ) from exc
        if "email" in msg:
            raise ValueError(f"Email '{doc['email']}' is already registered.") from exc
        raise ValueError("Duplicate member record rejected by unique index.") from exc
    except WriteError as exc:
        raise ValueError(
            f"MongoDB schema validation rejected the member: {exc.details.get('errmsg', str(exc))}"
        ) from exc


def update_member(
    member_id: str | ObjectId,
    name: str,
    registration_no: str,
    email: str,
    department: str = "",
    phone: str = "",
    db: Database | None = None,
) -> dict:
    database = db if db is not None else get_db()
    oid = _to_object_id(member_id, "member ID")
    if not database.members.find_one({"_id": oid}):
        raise ValueError("Member not found.")

    update_fields = {
        "name": name.strip(),
        "registrationNo": registration_no.strip().upper(),
        "email": email.strip().lower(),
        "department": department.strip(),
        "phone": phone.strip(),
    }
    try:
        database.members.update_one({"_id": oid}, {"$set": update_fields})
        return database.members.find_one({"_id": oid})
    except DuplicateKeyError as exc:
        msg = str(exc)
        if "registrationNo" in msg:
            raise ValueError(
                f"Registration number '{update_fields['registrationNo']}' is already in use."
            ) from exc
        if "email" in msg:
            raise ValueError(f"Email '{update_fields['email']}' is already in use.") from exc
        raise ValueError("Duplicate member details rejected by unique index.") from exc
    except WriteError as exc:
        raise ValueError(
            f"MongoDB schema validation rejected the update: {exc.details.get('errmsg', str(exc))}"
        ) from exc


def delete_member(member_id: str | ObjectId, db: Database | None = None) -> None:
    database = db if db is not None else get_db()
    oid = _to_object_id(member_id, "member ID")
    active = database.borrowRecords.count_documents({"memberId": oid, "status": "Issued"})
    if active > 0:
        raise ValueError(
            f"Cannot delete member while they have {active} unreturned book(s)."
        )
    res = database.members.delete_one({"_id": oid})
    if res.deleted_count == 0:
        raise ValueError("Member not found.")
