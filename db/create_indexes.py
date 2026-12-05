"""Create all planned MongoDB indexes for LibraTrack (Proposal Section 7).

Usage:
    python -m db.create_indexes
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database
from db.connection import get_db

INDEX_DEFINITIONS = [
    # Categories & Admins unique indexes
    ("categories", [("name", ASCENDING)], {"unique": True, "name": "idx_categories_name_unique"}),
    ("admins", [("email", ASCENDING)], {"unique": True, "name": "idx_admins_email_unique"}),
    # Proposal Section 7 — 7 planned indexes
    ("books", [("ISBN", ASCENDING)], {"unique": True, "name": "idx_books_isbn_unique"}),
    ("books", [("title", ASCENDING)], {"name": "idx_books_title"}),
    (
        "books",
        [("categoryId", ASCENDING), ("availableCopies", ASCENDING)],
        {"name": "idx_books_category_available"},
    ),
    (
        "members",
        [("registrationNo", ASCENDING)],
        {"unique": True, "name": "idx_members_regno_unique"},
    ),
    ("members", [("email", ASCENDING)], {"unique": True, "name": "idx_members_email_unique"}),
    (
        "borrowRecords",
        [("memberId", ASCENDING), ("status", ASCENDING)],
        {"name": "idx_borrow_member_status"},
    ),
    (
        "borrowRecords",
        [("bookId", ASCENDING), ("issueDate", DESCENDING)],
        {"name": "idx_borrow_book_issuedate"},
    ),
]


def create_indexes(db: Database | None = None) -> list[str]:
    """Create all unique, single-field, and compound indexes."""
    database = db if db is not None else get_db()
    created: list[str] = []
    for coll_name, keys, options in INDEX_DEFINITIONS:
        idx_name = database[coll_name].create_index(keys, **options)
        created.append(f"{coll_name}.{idx_name}")
        unique_label = " [UNIQUE]" if options.get("unique") else ""
        print(f"[+] Index ensured on {coll_name}: {keys}{unique_label} ({idx_name})")
    return created


def main() -> None:
    create_indexes()
    print("All LibraTrack indexes are ready.")


if __name__ == "__main__":
    main()
