"""Demonstration: MongoDB Indexing Performance Before vs. After (explain('executionStats')).

Maps to Proposal Section 7 & Evaluation Criterion 4 (Indexing).
Uses an isolated temporary database (`libratrack_index_bench`) so live data is untouched.

Usage:
    python -m demos.demo_indexes
"""

import os
import sys
from datetime import datetime, timedelta
from bson import ObjectId

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from db.connection import get_client
from db.create_indexes import create_indexes

BENCH_DB_NAME = "libratrack_index_bench"


def _extract_plan_stage(winning_plan: dict) -> str:
    """Recursively locate the leaf scan stage (COLLSCAN or IXSCAN) in a MongoDB plan."""
    if not isinstance(winning_plan, dict):
        return "UNKNOWN"
    stage = winning_plan.get("stage", "")
    if stage in ("COLLSCAN", "IXSCAN", "EXPRESS_IXSCAN"):
        idx = winning_plan.get("indexName")
        return f"{stage} ({idx})" if idx else stage
    for key in ("inputStage", "queryPlan"):
        if key in winning_plan:
            return _extract_plan_stage(winning_plan[key])
    if "inputStages" in winning_plan and winning_plan["inputStages"]:
        return _extract_plan_stage(winning_plan["inputStages"][0])
    return stage or "UNKNOWN"


def explain_query(collection, query: dict, sort_spec=None) -> dict:
    find_cmd: dict = {"find": collection.name, "filter": query}
    if sort_spec:
        find_cmd["sort"] = dict(sort_spec)
    explained = collection.database.command(
        "explain", find_cmd, verbosity="executionStats"
    )
    stats = explained["executionStats"]
    stage = _extract_plan_stage(explained["queryPlanner"]["winningPlan"])
    return {
        "stage": stage,
        "returned": stats.get("nReturned", 0),
        "docsExamined": stats.get("totalDocsExamined", 0),
        "keysExamined": stats.get("totalKeysExamined", 0),
        "timeMs": stats.get("executionTimeMillis", 0),
    }


def main() -> None:
    client = get_client()
    client.drop_database(BENCH_DB_NAME)
    db = client[BENCH_DB_NAME]

    try:
        # 1. Seed synthetic dataset large enough to show clear COLLSCAN vs IXSCAN differences
        cat_ids = [ObjectId() for _ in range(5)]
        db.categories.insert_many(
            [{"_id": cid, "name": f"Category {i}", "description": "Benchmark"} for i, cid in enumerate(cat_ids)]
        )

        num_books = 2500
        num_members = 1000
        num_borrows = 5000

        book_docs = [
            {
                "_id": ObjectId(),
                "title": f"Handbook of Computing Volume {i:04d}",
                "author": f"Author {i % 100}",
                "ISBN": f"978-0000-{i:05d}",
                "categoryId": cat_ids[i % len(cat_ids)],
                "category": f"Category {i % len(cat_ids)}",
                "totalCopies": 5,
                "availableCopies": i % 6,
            }
            for i in range(num_books)
        ]
        db.books.insert_many(book_docs)

        member_docs = [
            {
                "_id": ObjectId(),
                "name": f"Student {i:04d}",
                "registrationNo": f"FA23-BCS-{i:04d}",
                "email": f"student{i:04d}@cuiatd.edu.pk",
                "department": ["Computer Science", "Software Engineering", "Electrical Engineering"][i % 3],
                "phone": f"0300-{i:07d}",
            }
            for i in range(num_members)
        ]
        db.members.insert_many(member_docs)

        base_date = datetime(2026, 1, 1)
        borrow_docs = [
            {
                "memberId": member_docs[i % num_members]["_id"],
                "bookId": book_docs[i % num_books]["_id"],
                "issueDate": base_date + timedelta(days=i % 300),
                "dueDate": base_date + timedelta(days=(i % 300) + 14),
                "returnDate": None if i % 5 == 0 else base_date + timedelta(days=(i % 300) + 7),
                "status": "Issued" if i % 5 == 0 else "Returned",
            }
            for i in range(num_borrows)
        ]
        db.borrowRecords.insert_many(borrow_docs)

        target_book = book_docs[1875]
        target_member = member_docs[742]

        queries = [
            ("1. Books by ISBN", db.books, {"ISBN": target_book["ISBN"]}, None),
            ("2. Books by exact title", db.books, {"title": target_book["title"]}, None),
            (
                "3. Available books in category",
                db.books,
                {"categoryId": cat_ids[2], "availableCopies": {"$gt": 0}},
                None,
            ),
            ("4. Member by registrationNo", db.members, {"registrationNo": target_member["registrationNo"]}, None),
            (
                "5. Member active borrows",
                db.borrowRecords,
                {"memberId": target_member["_id"], "status": "Issued"},
                None,
            ),
            (
                "6. Book recent borrow history",
                db.borrowRecords,
                {"bookId": target_book["_id"]},
                [("issueDate", -1)],
            ),
        ]

        print("=" * 94)
        print(
            f"LibraTrack — Index Benchmark ({num_books} books, {num_members} members, {num_borrows} borrowRecords)"
        )
        print("=" * 94)

        before_results = [explain_query(coll, q, s) for _, coll, q, s in queries]

        print("\nCreating all 7 planned LibraTrack indexes...")
        create_indexes(db)

        after_results = [explain_query(coll, q, s) for _, coll, q, s in queries]

        print("\n" + "-" * 94)
        print(
            f"{'Query':<32} | {'BEFORE (Stage / Docs)':<26} | {'AFTER (Stage / Docs)':<30}"
        )
        print("-" * 94)
        for (label, _, _, _), b, a in zip(queries, before_results, after_results):
            b_str = f"{b['stage']} ({b['docsExamined']} docs, {b['timeMs']}ms)"
            a_str = f"{a['stage']} ({a['docsExamined']} docs, {a['timeMs']}ms)"
            print(f"{label:<32} | {b_str:<26} | {a_str}")
        print("-" * 94)
    finally:
        client.drop_database(BENCH_DB_NAME)
        print(f"Cleaned up temporary benchmark database '{BENCH_DB_NAME}'.")


if __name__ == "__main__":
    main()
