"""Demonstration: Conditional Atomic Updates ($inc) & Multi-Document Transaction Rollback.

Maps to Proposal Section 8 & Evaluation Criterion 6 (Database Safety).

Usage:
    python -m demos.demo_transaction
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from db.connection import get_db, get_deployment_info
from services.borrow_service import issue_book, return_book


def main() -> None:
    db = get_db()
    info = get_deployment_info(db.client)

    print("=" * 78)
    print("LibraTrack — Atomic Updates & Multi-Document Transaction Demonstration")
    print("=" * 78)
    print(f"Deployment Mode       : {info['mode']}")
    print(f"Transactions Supported: {info['transactions_supported']}")
    print("-" * 78)

    member = db.members.find_one()
    book = db.books.find_one({"availableCopies": {"$gt": 0}})
    if not member or not book:
        print("Please run `python -m db.seed_data --force` first.")
        sys.exit(1)

    book_id = book["_id"]
    member_id = member["_id"]

    # ------------------------------------------------------------------
    # Test 1: Atomic $inc Issue + Return Round-Trip
    # ------------------------------------------------------------------
    print("\n[Test 1] Conditional Atomic $inc Issue & Return")
    initial_copies = db.books.find_one({"_id": book_id})["availableCopies"]
    print(f"  Book: '{book['title']}' | Initial availableCopies = {initial_copies}")

    issued = issue_book(member_id, book_id, db=db)
    after_issue = db.books.find_one({"_id": book_id})["availableCopies"]
    print(
        f"  After issue  ({issued['executionMode']}): availableCopies = {after_issue} "
        f"(record _id={issued['record']['_id']})"
    )
    assert after_issue == initial_copies - 1

    returned = return_book(issued["record"]["_id"], db=db)
    after_return = db.books.find_one({"_id": book_id})["availableCopies"]
    print(f"  After return ({returned['executionMode']}): availableCopies = {after_return}")
    assert after_return == initial_copies

    # Clean up the temporary test record so sample dataset stays pristine
    db.borrowRecords.delete_one({"_id": issued["record"]["_id"]})
    print("  [PASS] Atomic $inc accurately decremented and restored availableCopies.")

    # ------------------------------------------------------------------
    # Test 2: Guard Against Issuing When availableCopies == 0
    # ------------------------------------------------------------------
    print("\n[Test 2] Conditional Guard: Reject Issue When availableCopies == 0")
    cat = db.categories.find_one()
    zero_book_res = db.books.insert_one(
        {
            "title": "Zero Stock Guard Test Book",
            "author": "LibraTrack Test",
            "ISBN": "999-ZERO-STOCK-TEST",
            "categoryId": cat["_id"],
            "category": cat["name"],
            "totalCopies": 1,
            "availableCopies": 0,
        }
    )
    try:
        try:
            issue_book(member_id, zero_book_res.inserted_id, db=db)
            print("  [FAIL] Unexpectedly issued a book with 0 available copies!")
            sys.exit(1)
        except ValueError as exc:
            print(f"  [PASS] Rejected cleanly: {exc}")
            still_zero = db.books.find_one({"_id": zero_book_res.inserted_id})["availableCopies"]
            assert still_zero == 0
            print(f"  Verified availableCopies remained {still_zero} (never went negative).")
    finally:
        db.books.delete_one({"_id": zero_book_res.inserted_id})

    # ------------------------------------------------------------------
    # Test 3: Forced Failure Mid-Operation (Transaction Rollback Demo)
    # ------------------------------------------------------------------
    print("\n[Test 3] Forced Error Mid-Issue (All-or-Nothing Rollback Verification)")
    before_copies = db.books.find_one({"_id": book_id})["availableCopies"]
    before_borrows = db.borrowRecords.count_documents({})

    try:
        issue_book(member_id, book_id, db=db, fail_after_decrement=True)
        print("  [FAIL] Simulated error did not trigger!")
        sys.exit(1)
    except RuntimeError as exc:
        print(f"  Triggered intentional error: {exc}")

    after_copies = db.books.find_one({"_id": book_id})["availableCopies"]
    after_borrows = db.borrowRecords.count_documents({})
    print(f"  books.availableCopies : before={before_copies}, after={after_copies}")
    print(f"  borrowRecords count   : before={before_borrows}, after={after_borrows}")

    assert before_copies == after_copies
    assert before_borrows == after_borrows

    if info["transactions_supported"]:
        print("  [PASS] Native MongoDB multi-document transaction aborted and rolled back both collections.")
    else:
        print(
            "  [PASS*] Standalone MongoDB detected: compensating atomic $inc restored availableCopies.\n"
            "  Note (Proposal Section 8.2): Native MongoDB transactions require a replica set.\n"
            "  See README.md for the 3-step command to enable a local single-node replica set (rs0)."
        )
    print("=" * 78)


if __name__ == "__main__":
    main()
