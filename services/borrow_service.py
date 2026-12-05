"""Book Issue & Return services using conditional atomic updates and MongoDB transactions."""

from datetime import datetime, timedelta
from bson import ObjectId
from pymongo import DESCENDING, ReturnDocument
from pymongo.database import Database
from pymongo.errors import PyMongoError

from config import Config
from db.connection import get_db, supports_transactions


def _to_object_id(value: str | ObjectId, label: str = "ID") -> ObjectId:
    if isinstance(value, ObjectId):
        return value
    try:
        return ObjectId(str(value))
    except Exception as exc:
        raise ValueError(f"Invalid {label}: {value}") from exc


def list_borrow_records(status_filter: str = "all", db: Database | None = None) -> list[dict]:
    """List borrow records joined with book and member details."""
    database = db if db is not None else get_db()
    pipeline: list[dict] = []

    if status_filter in ("Issued", "Returned"):
        pipeline.append({"$match": {"status": status_filter}})

    pipeline.extend(
        [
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
            {
                "$lookup": {
                    "from": "members",
                    "localField": "memberId",
                    "foreignField": "_id",
                    "as": "member",
                }
            },
            {"$unwind": {"path": "$member", "preserveNullAndEmptyArrays": True}},
        ]
    )
    return list(database.borrowRecords.aggregate(pipeline))


def issue_book(
    member_id: str | ObjectId,
    book_id: str | ObjectId,
    issue_date: datetime | None = None,
    due_date: datetime | None = None,
    db: Database | None = None,
    fail_after_decrement: bool = False,
) -> dict:
    """Issue a book safely using a conditional atomic $inc update (and transaction if supported).

    Args:
        member_id: ObjectId or hex string of the borrowing member.
        book_id: ObjectId or hex string of the book to issue.
        issue_date: Optional issue timestamp (defaults to now).
        due_date: Optional due date (defaults to issue_date + DEFAULT_LOAN_DAYS).
        db: Optional PyMongo Database handle.
        fail_after_decrement: If True, raises a simulated error right after decrementing
            availableCopies to demonstrate transaction rollback behavior.
    """
    database = db if db is not None else get_db()
    client = database.client
    member_oid = _to_object_id(member_id, "member ID")
    book_oid = _to_object_id(book_id, "book ID")

    issue_dt = issue_date or datetime.now()
    due_dt = due_date or (issue_dt + timedelta(days=Config.DEFAULT_LOAN_DAYS))
    if due_dt < issue_dt:
        raise ValueError("Due date cannot be earlier than the issue date.")

    use_txn = supports_transactions(client)

    def _perform_issue(session=None) -> dict:
        member = database.members.find_one({"_id": member_oid}, session=session)
        if not member:
            raise ValueError("Selected member does not exist.")

        book_exists = database.books.find_one({"_id": book_oid}, session=session)
        if not book_exists:
            raise ValueError("Selected book does not exist.")

        # Conditional atomic decrement: guarantees availableCopies never goes negative
        updated_book = database.books.find_one_and_update(
            {"_id": book_oid, "availableCopies": {"$gt": 0}},
            {"$inc": {"availableCopies": -1}},
            return_document=ReturnDocument.AFTER,
            session=session,
        )
        if updated_book is None:
            raise ValueError(f"'{book_exists['title']}' has no available copies right now.")

        if fail_after_decrement:
            raise RuntimeError(
                "Simulated failure after decrementing availableCopies (rollback verification)."
            )

        borrow_doc = {
            "memberId": member_oid,
            "bookId": book_oid,
            "issueDate": issue_dt,
            "dueDate": due_dt,
            "returnDate": None,
            "status": "Issued",
        }
        res = database.borrowRecords.insert_one(borrow_doc, session=session)
        borrow_doc["_id"] = res.inserted_id
        return {
            "record": borrow_doc,
            "bookTitle": updated_book["title"],
            "memberName": member["name"],
            "remainingCopies": updated_book["availableCopies"],
            "executionMode": "transaction" if session is not None else "atomic_standalone",
        }

    if use_txn:
        with client.start_session() as session:
            return session.with_transaction(lambda s: _perform_issue(session=s))

    # Standalone MongoDB fallback: conditional atomic $inc with explicit compensating rollback
    member = database.members.find_one({"_id": member_oid})
    if not member:
        raise ValueError("Selected member does not exist.")

    book_exists = database.books.find_one({"_id": book_oid})
    if not book_exists:
        raise ValueError("Selected book does not exist.")

    updated_book = database.books.find_one_and_update(
        {"_id": book_oid, "availableCopies": {"$gt": 0}},
        {"$inc": {"availableCopies": -1}},
        return_document=ReturnDocument.AFTER,
    )
    if updated_book is None:
        raise ValueError(f"'{book_exists['title']}' has no available copies right now.")

    try:
        if fail_after_decrement:
            raise RuntimeError(
                "Simulated failure after decrementing availableCopies (standalone mode)."
            )
        borrow_doc = {
            "memberId": member_oid,
            "bookId": book_oid,
            "issueDate": issue_dt,
            "dueDate": due_dt,
            "returnDate": None,
            "status": "Issued",
        }
        res = database.borrowRecords.insert_one(borrow_doc)
        borrow_doc["_id"] = res.inserted_id
        return {
            "record": borrow_doc,
            "bookTitle": updated_book["title"],
            "memberName": member["name"],
            "remainingCopies": updated_book["availableCopies"],
            "executionMode": "atomic_standalone",
        }
    except Exception:
        # Compensating atomic increment so standalone mode doesn't leak lost copies
        database.books.update_one(
            {"_id": book_oid, "$expr": {"$lt": ["$availableCopies", "$totalCopies"]}},
            {"$inc": {"availableCopies": 1}},
        )
        raise


def return_book(
    record_id: str | ObjectId,
    return_date: datetime | None = None,
    db: Database | None = None,
) -> dict:
    """Record a book return safely using conditional atomic updates (and transaction if supported)."""
    database = db if db is not None else get_db()
    client = database.client
    rec_oid = _to_object_id(record_id, "borrow record ID")
    return_dt = return_date or datetime.now()
    use_txn = supports_transactions(client)

    def _perform_return(session=None) -> dict:
        # Conditional atomic status transition prevents double-return race conditions
        updated_record = database.borrowRecords.find_one_and_update(
            {"_id": rec_oid, "status": "Issued"},
            {"$set": {"status": "Returned", "returnDate": return_dt}},
            return_document=ReturnDocument.AFTER,
            session=session,
        )
        if updated_record is None:
            existing = database.borrowRecords.find_one({"_id": rec_oid}, session=session)
            if not existing:
                raise ValueError("Borrow record not found.")
            raise ValueError("This book has already been returned.")

        updated_book = database.books.find_one_and_update(
            {
                "_id": updated_record["bookId"],
                "$expr": {"$lt": ["$availableCopies", "$totalCopies"]},
            },
            {"$inc": {"availableCopies": 1}},
            return_document=ReturnDocument.AFTER,
            session=session,
        )
        if updated_book is None:
            raise PyMongoError(
                "Could not increment availableCopies because it is already at totalCopies."
            )

        return {
            "record": updated_record,
            "bookTitle": updated_book["title"],
            "availableCopies": updated_book["availableCopies"],
            "executionMode": "transaction" if session is not None else "atomic_standalone",
        }

    if use_txn:
        with client.start_session() as session:
            return session.with_transaction(lambda s: _perform_return(session=s))

    return _perform_return(session=None)
