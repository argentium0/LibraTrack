"""MongoDB aggregation pipelines for LibraTrack dashboard metrics and reports (Proposal Section 11)."""

from pymongo.database import Database
from db.connection import get_db


# ---------------------------------------------------------------------------
# Reusable Pipeline Definitions (also displayed in UI & CLI demos)
# ---------------------------------------------------------------------------

PIPELINE_CURRENTLY_ISSUED = [
    {"$match": {"status": "Issued"}},
    {
        "$lookup": {
            "from": "books",
            "localField": "bookId",
            "foreignField": "_id",
            "as": "book",
        }
    },
    {"$unwind": "$book"},
    {
        "$lookup": {
            "from": "members",
            "localField": "memberId",
            "foreignField": "_id",
            "as": "member",
        }
    },
    {"$unwind": "$member"},
    {"$sort": {"dueDate": 1}},
    {
        "$project": {
            "_id": 1,
            "bookTitle": "$book.title",
            "ISBN": "$book.ISBN",
            "memberName": "$member.name",
            "registrationNo": "$member.registrationNo",
            "department": "$member.department",
            "issueDate": 1,
            "dueDate": 1,
            "status": 1,
        }
    },
]

PIPELINE_MOST_BORROWED_BOOKS = [
    {"$group": {"_id": "$bookId", "borrowCount": {"$sum": 1}}},
    {"$sort": {"borrowCount": -1}},
    {"$limit": 5},
    {
        "$lookup": {
            "from": "books",
            "localField": "_id",
            "foreignField": "_id",
            "as": "book",
        }
    },
    {"$unwind": "$book"},
    {
        "$project": {
            "_id": 0,
            "bookId": "$_id",
            "title": "$book.title",
            "author": "$book.author",
            "ISBN": "$book.ISBN",
            "category": "$book.category",
            "borrowCount": 1,
        }
    },
]

PIPELINE_BORROWING_BY_DEPARTMENT = [
    {
        "$lookup": {
            "from": "members",
            "localField": "memberId",
            "foreignField": "_id",
            "as": "member",
        }
    },
    {"$unwind": "$member"},
    {
        "$group": {
            "_id": {"$ifNull": ["$member.department", "Unspecified"]},
            "totalBorrows": {"$sum": 1},
            "currentlyIssued": {
                "$sum": {"$cond": [{"$eq": ["$status", "Issued"]}, 1, 0]}
            },
            "returnedCount": {
                "$sum": {"$cond": [{"$eq": ["$status", "Returned"]}, 1, 0]}
            },
        }
    },
    {"$sort": {"totalBorrows": -1, "_id": 1}},
    {
        "$project": {
            "_id": 0,
            "department": "$_id",
            "totalBorrows": 1,
            "currentlyIssued": 1,
            "returnedCount": 1,
        }
    },
]

PIPELINE_MONTHLY_SUMMARY = [
    {
        "$group": {
            "_id": {
                "year": {"$year": "$issueDate"},
                "month": {"$month": "$issueDate"},
            },
            "totalIssues": {"$sum": 1},
            "returnedCount": {
                "$sum": {"$cond": [{"$eq": ["$status", "Returned"]}, 1, 0]}
            },
            "activeCount": {
                "$sum": {"$cond": [{"$eq": ["$status", "Issued"]}, 1, 0]}
            },
        }
    },
    {"$sort": {"_id.year": 1, "_id.month": 1}},
    {
        "$project": {
            "_id": 0,
            "year": "$_id.year",
            "month": "$_id.month",
            "totalIssues": 1,
            "returnedCount": 1,
            "activeCount": 1,
        }
    },
]


def get_dashboard_stats(db: Database | None = None) -> dict:
    """Return high-level counts for the LibraTrack dashboard."""
    database = db if db is not None else get_db()
    copies_agg = list(
        database.books.aggregate(
            [
                {
                    "$group": {
                        "_id": None,
                        "totalCopies": {"$sum": "$totalCopies"},
                        "availableCopies": {"$sum": "$availableCopies"},
                    }
                }
            ]
        )
    )
    totals = copies_agg[0] if copies_agg else {"totalCopies": 0, "availableCopies": 0}
    return {
        "totalTitles": database.books.count_documents({}),
        "totalCopies": totals["totalCopies"],
        "availableCopies": totals["availableCopies"],
        "totalMembers": database.members.count_documents({}),
        "totalCategories": database.categories.count_documents({}),
        "currentlyIssued": database.borrowRecords.count_documents({"status": "Issued"}),
        "totalBorrowRecords": database.borrowRecords.count_documents({}),
    }


def report_currently_issued(db: Database | None = None) -> list[dict]:
    database = db if db is not None else get_db()
    return list(database.borrowRecords.aggregate(PIPELINE_CURRENTLY_ISSUED))


def report_most_borrowed_books(db: Database | None = None) -> list[dict]:
    database = db if db is not None else get_db()
    return list(database.borrowRecords.aggregate(PIPELINE_MOST_BORROWED_BOOKS))


def report_borrowing_by_department(db: Database | None = None) -> list[dict]:
    database = db if db is not None else get_db()
    return list(database.borrowRecords.aggregate(PIPELINE_BORROWING_BY_DEPARTMENT))


def report_monthly_summary(db: Database | None = None) -> list[dict]:
    database = db if db is not None else get_db()
    return list(database.borrowRecords.aggregate(PIPELINE_MONTHLY_SUMMARY))
