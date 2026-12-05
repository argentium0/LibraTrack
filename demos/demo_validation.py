"""Demonstration: MongoDB Schema Validation ($jsonSchema + $expr) & Unique Index Enforcement.

Maps to Proposal Section 9 & Evaluation Criterion 3 (Data Integrity).

Usage:
    python -m demos.demo_validation
"""

import os
import sys
from datetime import datetime, timedelta
from bson import ObjectId
from pymongo.errors import DuplicateKeyError, WriteError

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from db.connection import get_db


def run_case(label: str, fn) -> bool:
    try:
        fn()
        print(f"  [FAIL] {label}\n         Unexpectedly accepted by MongoDB!")
        return False
    except DuplicateKeyError as exc:
        print(f"  [PASS] {label}\n         Rejected (DuplicateKeyError): {exc.details.get('errmsg', exc)}")
        return True
    except WriteError as exc:
        print(f"  [PASS] {label}\n         Rejected (WriteError code {exc.code}): {exc.details.get('errmsg', exc)}")
        return True


def main() -> None:
    db = get_db()
    sample_cat = db.categories.find_one()
    sample_book = db.books.find_one()
    sample_member = db.members.find_one()

    if not sample_cat or not sample_book or not sample_member:
        print("Database appears empty. Run `python -m db.seed_data --force` first.")
        sys.exit(1)

    print("=" * 76)
    print("LibraTrack — MongoDB Schema Validation & Unique Index Demonstration")
    print("=" * 76)

    now = datetime.now()
    cases = [
        (
            "1. Books: Missing required 'title' field",
            lambda: db.books.insert_one(
                {
                    "author": "Test Author",
                    "ISBN": "999-TEST-001",
                    "categoryId": sample_cat["_id"],
                    "totalCopies": 3,
                    "availableCopies": 3,
                }
            ),
        ),
        (
            "2. Books: Negative availableCopies (-2)",
            lambda: db.books.insert_one(
                {
                    "title": "Invalid Copy Book",
                    "author": "Test Author",
                    "ISBN": "999-TEST-002",
                    "categoryId": sample_cat["_id"],
                    "totalCopies": 3,
                    "availableCopies": -2,
                }
            ),
        ),
        (
            "3. Books: availableCopies (5) > totalCopies (3) [$expr rule]",
            lambda: db.books.insert_one(
                {
                    "title": "Impossible Stock Book",
                    "author": "Test Author",
                    "ISBN": "999-TEST-003",
                    "categoryId": sample_cat["_id"],
                    "totalCopies": 3,
                    "availableCopies": 5,
                }
            ),
        ),
        (
            f"4. Books: Duplicate ISBN ('{sample_book['ISBN']}') [Unique Index]",
            lambda: db.books.insert_one(
                {
                    "title": "Duplicate ISBN Attempt",
                    "author": "Test Author",
                    "ISBN": sample_book["ISBN"],
                    "categoryId": sample_cat["_id"],
                    "totalCopies": 2,
                    "availableCopies": 2,
                }
            ),
        ),
        (
            "5. Members: Missing required 'email' field",
            lambda: db.members.insert_one(
                {
                    "name": "No Email Student",
                    "registrationNo": "FA23-TEST-999",
                }
            ),
        ),
        (
            f"6. Members: Duplicate registrationNo ('{sample_member['registrationNo']}') [Unique Index]",
            lambda: db.members.insert_one(
                {
                    "name": "Duplicate Student",
                    "registrationNo": sample_member["registrationNo"],
                    "email": "unique.test@cuiatd.edu.pk",
                }
            ),
        ),
        (
            "7. BorrowRecords: Invalid status ('Lost' not in ['Issued', 'Returned'])",
            lambda: db.borrowRecords.insert_one(
                {
                    "memberId": sample_member["_id"],
                    "bookId": sample_book["_id"],
                    "issueDate": now,
                    "dueDate": now + timedelta(days=14),
                    "status": "Lost",
                }
            ),
        ),
        (
            "8. BorrowRecords: bookId is a string instead of ObjectId",
            lambda: db.borrowRecords.insert_one(
                {
                    "memberId": sample_member["_id"],
                    "bookId": "not-an-object-id",
                    "issueDate": now,
                    "dueDate": now + timedelta(days=14),
                    "status": "Issued",
                }
            ),
        ),
    ]

    passed = sum(1 for label, fn in cases if run_case(label, fn))
    print("-" * 76)
    print(f"Summary: {passed}/{len(cases)} invalid/duplicate writes rejected by MongoDB.")
    if passed != len(cases):
        sys.exit(1)


if __name__ == "__main__":
    main()
