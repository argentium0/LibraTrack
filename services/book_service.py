"""Book and Category management services backed by PyMongo."""

import re
from bson import ObjectId
from pymongo import ASCENDING
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError, WriteError

from db.connection import get_db


def _to_object_id(value: str | ObjectId, label: str = "ID") -> ObjectId:
    if isinstance(value, ObjectId):
        return value
    try:
        return ObjectId(str(value))
    except Exception as exc:
        raise ValueError(f"Invalid {label}: {value}") from exc


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------

def list_categories(db: Database | None = None) -> list[dict]:
    database = db if db is not None else get_db()
    categories = list(database.categories.find().sort("name", ASCENDING))
    # Attach book counts per category using aggregation
    counts = {
        row["_id"]: row["count"]
        for row in database.books.aggregate(
            [{"$group": {"_id": "$categoryId", "count": {"$sum": 1}}}]
        )
    }
    for cat in categories:
        cat["bookCount"] = counts.get(cat["_id"], 0)
    return categories


def create_category(name: str, description: str = "", db: Database | None = None) -> dict:
    database = db if db is not None else get_db()
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Category name is required.")
    doc = {"name": clean_name, "description": description.strip()}
    try:
        res = database.categories.insert_one(doc)
        doc["_id"] = res.inserted_id
        return doc
    except DuplicateKeyError as exc:
        raise ValueError(f"A category named '{clean_name}' already exists.") from exc
    except WriteError as exc:
        raise ValueError(f"Validation error: {exc.details.get('errmsg', str(exc))}") from exc


def delete_category(category_id: str | ObjectId, db: Database | None = None) -> None:
    database = db if db is not None else get_db()
    oid = _to_object_id(category_id, "category ID")
    if database.books.count_documents({"categoryId": oid}) > 0:
        raise ValueError("Cannot delete a category that still has books assigned to it.")
    res = database.categories.delete_one({"_id": oid})
    if res.deleted_count == 0:
        raise ValueError("Category not found.")


# ---------------------------------------------------------------------------
# Books
# ---------------------------------------------------------------------------

def list_books(
    search: str = "",
    category_id: str = "",
    available_only: bool = False,
    db: Database | None = None,
) -> list[dict]:
    """Search and filter books using index-friendly MongoDB queries."""
    database = db if db is not None else get_db()
    query: dict = {}

    if category_id:
        query["categoryId"] = _to_object_id(category_id, "category ID")

    if available_only:
        query["availableCopies"] = {"$gt": 0}

    clean_search = search.strip()
    if clean_search:
        escaped = re.escape(clean_search)
        query["$or"] = [
            {"title": {"$regex": escaped, "$options": "i"}},
            {"author": {"$regex": escaped, "$options": "i"}},
            {"ISBN": clean_search},
            {"ISBN": {"$regex": escaped, "$options": "i"}},
        ]

    return list(database.books.find(query).sort("title", ASCENDING))


def get_book(book_id: str | ObjectId, db: Database | None = None) -> dict | None:
    database = db if db is not None else get_db()
    oid = _to_object_id(book_id, "book ID")
    return database.books.find_one({"_id": oid})


def create_book(
    title: str,
    author: str,
    isbn: str,
    category_id: str | ObjectId,
    total_copies: int,
    available_copies: int | None = None,
    db: Database | None = None,
) -> dict:
    database = db if db is not None else get_db()
    cat_oid = _to_object_id(category_id, "category ID")
    category = database.categories.find_one({"_id": cat_oid})
    if not category:
        raise ValueError("Selected category does not exist.")

    total = int(total_copies)
    available = total if available_copies is None else int(available_copies)

    doc = {
        "title": title.strip(),
        "author": author.strip(),
        "ISBN": isbn.strip(),
        "categoryId": cat_oid,
        "category": category["name"],
        "totalCopies": total,
        "availableCopies": available,
    }
    try:
        res = database.books.insert_one(doc)
        doc["_id"] = res.inserted_id
        return doc
    except DuplicateKeyError as exc:
        raise ValueError(f"A book with ISBN '{doc['ISBN']}' already exists.") from exc
    except WriteError as exc:
        raise ValueError(
            f"MongoDB schema validation rejected the book: {exc.details.get('errmsg', str(exc))}"
        ) from exc


def update_book(
    book_id: str | ObjectId,
    title: str,
    author: str,
    isbn: str,
    category_id: str | ObjectId,
    total_copies: int,
    db: Database | None = None,
) -> dict:
    database = db if db is not None else get_db()
    oid = _to_object_id(book_id, "book ID")
    existing = database.books.find_one({"_id": oid})
    if not existing:
        raise ValueError("Book not found.")

    cat_oid = _to_object_id(category_id, "category ID")
    category = database.categories.find_one({"_id": cat_oid})
    if not category:
        raise ValueError("Selected category does not exist.")

    new_total = int(total_copies)
    currently_issued = existing["totalCopies"] - existing["availableCopies"]
    if new_total < currently_issued:
        raise ValueError(
            f"Total copies ({new_total}) cannot be less than currently issued copies ({currently_issued})."
        )
    new_available = new_total - currently_issued

    update_fields = {
        "title": title.strip(),
        "author": author.strip(),
        "ISBN": isbn.strip(),
        "categoryId": cat_oid,
        "category": category["name"],
        "totalCopies": new_total,
        "availableCopies": new_available,
    }

    try:
        database.books.update_one({"_id": oid}, {"$set": update_fields})
        return database.books.find_one({"_id": oid})
    except DuplicateKeyError as exc:
        raise ValueError(f"Another book already uses ISBN '{update_fields['ISBN']}'.") from exc
    except WriteError as exc:
        raise ValueError(
            f"MongoDB schema validation rejected the update: {exc.details.get('errmsg', str(exc))}"
        ) from exc


def delete_book(book_id: str | ObjectId, db: Database | None = None) -> None:
    database = db if db is not None else get_db()
    oid = _to_object_id(book_id, "book ID")
    active_loans = database.borrowRecords.count_documents({"bookId": oid, "status": "Issued"})
    if active_loans > 0:
        raise ValueError(
            f"Cannot delete this book because {active_loans} copy/copies are currently issued."
        )
    res = database.books.delete_one({"_id": oid})
    if res.deleted_count == 0:
        raise ValueError("Book not found.")
