"""Seed deterministic sample data for LibraTrack demonstrations and report verification.

Usage:
    python -m db.seed_data           # Seeds only if collections are empty
    python -m db.seed_data --force   # Resets collections, re-applies validators/indexes, and seeds
"""

import argparse
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pymongo.database import Database
from werkzeug.security import generate_password_hash
from db.connection import get_db
from db.setup_db import setup_database
from db.create_indexes import create_indexes

DEFAULT_ADMIN_EMAIL = "admin@libratrack.io"
DEFAULT_ADMIN_PASSWORD = "Admin@123"
DEFAULT_STUDENT_PASSWORD = "Student@123"


SAMPLE_CATEGORIES = [
    {
        "name": "Database Systems",
        "description": "Relational, NoSQL, distributed storage, and query optimization.",
    },
    {
        "name": "Software Engineering",
        "description": "Software architecture, clean code, testing, and project management.",
    },
    {
        "name": "Artificial Intelligence",
        "description": "Machine learning, deep learning, NLP, and intelligent agents.",
    },
    {
        "name": "Computer Networks",
        "description": "Network protocols, security, routing, and distributed communication.",
    },
    {
        "name": "Operating Systems",
        "description": "Process management, concurrency, memory, and file systems.",
    },
]

SAMPLE_BOOKS = [
    {
        "title": "Designing Data-Intensive Applications",
        "author": "Martin Kleppmann",
        "ISBN": "978-1449373320",
        "category": "Database Systems",
        "totalCopies": 5,
    },
    {
        "title": "MongoDB: The Definitive Guide",
        "author": "Shannon Bradshaw",
        "ISBN": "978-1491954461",
        "category": "Database Systems",
        "totalCopies": 4,
    },
    {
        "title": "Database System Concepts",
        "author": "Abraham Silberschatz",
        "ISBN": "978-0078022159",
        "category": "Database Systems",
        "totalCopies": 6,
    },
    {
        "title": "NoSQL Distilled",
        "author": "Pramod J. Sadalage",
        "ISBN": "978-0321826626",
        "category": "Database Systems",
        "totalCopies": 3,
    },
    {
        "title": "Clean Code",
        "author": "Robert C. Martin",
        "ISBN": "978-0132350884",
        "category": "Software Engineering",
        "totalCopies": 5,
    },
    {
        "title": "The Pragmatic Programmer",
        "author": "Andrew Hunt & David Thomas",
        "ISBN": "978-0135957059",
        "category": "Software Engineering",
        "totalCopies": 4,
    },
    {
        "title": "Design Patterns",
        "author": "Erich Gamma et al.",
        "ISBN": "978-0201633610",
        "category": "Software Engineering",
        "totalCopies": 3,
    },
    {
        "title": "Artificial Intelligence: A Modern Approach",
        "author": "Stuart Russell & Peter Norvig",
        "ISBN": "978-0134610993",
        "category": "Artificial Intelligence",
        "totalCopies": 4,
    },
    {
        "title": "Hands-On Machine Learning",
        "author": "Aurelien Geron",
        "ISBN": "978-1098125974",
        "category": "Artificial Intelligence",
        "totalCopies": 5,
    },
    {
        "title": "Deep Learning",
        "author": "Ian Goodfellow",
        "ISBN": "978-0262035613",
        "category": "Artificial Intelligence",
        "totalCopies": 3,
    },
    {
        "title": "Computer Networking: A Top-Down Approach",
        "author": "James F. Kurose",
        "ISBN": "978-0136681557",
        "category": "Computer Networks",
        "totalCopies": 4,
    },
    {
        "title": "TCP/IP Illustrated, Vol. 1",
        "author": "Kevin R. Fall",
        "ISBN": "978-0321336316",
        "category": "Computer Networks",
        "totalCopies": 2,
    },
    {
        "title": "Operating System Concepts",
        "author": "Abraham Silberschatz",
        "ISBN": "978-1119800361",
        "category": "Operating Systems",
        "totalCopies": 5,
    },
    {
        "title": "Operating Systems: Three Easy Pieces",
        "author": "Remzi H. Arpaci-Dusseau",
        "ISBN": "978-1985086593",
        "category": "Operating Systems",
        "totalCopies": 4,
    },
    {
        "title": "Modern Operating Systems",
        "author": "Andrew S. Tanenbaum",
        "ISBN": "978-0133591620",
        "category": "Operating Systems",
        "totalCopies": 2,
    },
]

SAMPLE_MEMBERS = [
    {
        "name": "Abdul Ahad",
        "registrationNo": "FA23-BCS-005",
        "email": "abdul.ahad@cuiatd.edu.pk",
        "department": "Computer Science",
        "phone": "0300-1112205",
    },
    {
        "name": "Muhammad Abdullah",
        "registrationNo": "FA23-BCS-051",
        "email": "m.abdullah@cuiatd.edu.pk",
        "department": "Computer Science",
        "phone": "0301-1112251",
    },
    {
        "name": "Ayesha Siddiqui",
        "registrationNo": "FA23-BCS-018",
        "email": "ayesha.siddiqui@cuiatd.edu.pk",
        "department": "Computer Science",
        "phone": "0302-1112218",
    },
    {
        "name": "Hamza Tariq",
        "registrationNo": "FA23-BSE-012",
        "email": "hamza.tariq@cuiatd.edu.pk",
        "department": "Software Engineering",
        "phone": "0303-1112212",
    },
    {
        "name": "Zainab Malik",
        "registrationNo": "FA23-BSE-029",
        "email": "zainab.malik@cuiatd.edu.pk",
        "department": "Software Engineering",
        "phone": "0304-1112229",
    },
    {
        "name": "Usman Farooq",
        "registrationNo": "FA23-BSE-044",
        "email": "usman.farooq@cuiatd.edu.pk",
        "department": "Software Engineering",
        "phone": "0305-1112244",
    },
    {
        "name": "Fatima Noor",
        "registrationNo": "FA23-BEE-009",
        "email": "fatima.noor@cuiatd.edu.pk",
        "department": "Electrical Engineering",
        "phone": "0306-1112209",
    },
    {
        "name": "Bilal Ahmed",
        "registrationNo": "FA23-BEE-033",
        "email": "bilal.ahmed@cuiatd.edu.pk",
        "department": "Electrical Engineering",
        "phone": "0307-1112233",
    },
    {
        "name": "Hira Javed",
        "registrationNo": "FA23-BAI-014",
        "email": "hira.javed@cuiatd.edu.pk",
        "department": "Artificial Intelligence",
        "phone": "0308-1112214",
    },
    {
        "name": "Saad Khan",
        "registrationNo": "FA23-BAI-027",
        "email": "saad.khan@cuiatd.edu.pk",
        "department": "Artificial Intelligence",
        "phone": "0309-1112227",
    },
]

# Deterministic borrowing history spanning 4 months:
# Tuple: (member_regNo, book_ISBN, issue_date_iso, status, return_offset_days_or_None)
SAMPLE_BORROWS = [
    # September 2026 (4 borrows, all returned)
    ("FA23-BCS-005", "978-1449373320", "2026-09-05", "Returned", 10),
    ("FA23-BCS-051", "978-1491954461", "2026-09-09", "Returned", 12),
    ("FA23-BSE-012", "978-0132350884", "2026-09-15", "Returned", 9),
    ("FA23-BAI-014", "978-1098125974", "2026-09-22", "Returned", 11),
    # October 2026 (6 borrows, all returned)
    ("FA23-BCS-018", "978-1449373320", "2026-10-02", "Returned", 13),
    ("FA23-BSE-029", "978-1491954461", "2026-10-06", "Returned", 8),
    ("FA23-BEE-009", "978-0136681557", "2026-10-10", "Returned", 14),
    ("FA23-BCS-005", "978-0132350884", "2026-10-14", "Returned", 7),
    ("FA23-BAI-027", "978-1098125974", "2026-10-18", "Returned", 10),
    ("FA23-BSE-044", "978-0135957059", "2026-10-24", "Returned", 11),
    # November 2026 (6 borrows: 4 returned, 2 currently issued)
    ("FA23-BCS-051", "978-1449373320", "2026-11-03", "Returned", 9),
    ("FA23-BEE-033", "978-1119800361", "2026-11-07", "Returned", 12),
    ("FA23-BAI-014", "978-1449373320", "2026-11-12", "Returned", 10),
    ("FA23-BSE-012", "978-1491954461", "2026-11-16", "Returned", 8),
    ("FA23-BCS-005", "978-1491954461", "2026-11-26", "Issued", None),
    ("FA23-BSE-029", "978-0132350884", "2026-11-28", "Issued", None),
    # December 2026 (4 borrows: all currently issued)
    ("FA23-BCS-018", "978-1449373320", "2026-12-01", "Issued", None),
    ("FA23-BAI-027", "978-1098125974", "2026-12-02", "Issued", None),
    ("FA23-BEE-009", "978-0136681557", "2026-12-03", "Issued", None),
    ("FA23-BCS-051", "978-1985086593", "2026-12-04", "Issued", None),
]


def seed_database(db: Database | None = None, force: bool = False) -> dict:
    """Populate categories, books, members, and borrowRecords with consistent counts."""
    database = db if db is not None else get_db()

    if force:
        setup_database(database, reset=True)
        create_indexes(database)
    else:
        if database.books.count_documents({}) > 0:
            print("[!] Database already contains data. Use --force to reset and re-seed.")
            return {
                "seeded": False,
                "categories": database.categories.count_documents({}),
                "books": database.books.count_documents({}),
                "members": database.members.count_documents({}),
                "borrowRecords": database.borrowRecords.count_documents({}),
            }
        setup_database(database, reset=False)
        create_indexes(database)

    # 1. Insert categories
    cat_map: dict[str, object] = {}
    for cat in SAMPLE_CATEGORIES:
        res = database.categories.insert_one(dict(cat))
        cat_map[cat["name"]] = res.inserted_id

    # Count active ('Issued') loans per ISBN so initial availableCopies matches borrowRecords exactly
    active_by_isbn: dict[str, int] = {}
    for _, isbn, _, status, _ in SAMPLE_BORROWS:
        if status == "Issued":
            active_by_isbn[isbn] = active_by_isbn.get(isbn, 0) + 1

    # 2. Insert books
    book_map: dict[str, object] = {}
    for book in SAMPLE_BOOKS:
        isbn = book["ISBN"]
        total = book["totalCopies"]
        available = total - active_by_isbn.get(isbn, 0)
        doc = {
            "title": book["title"],
            "author": book["author"],
            "ISBN": isbn,
            "categoryId": cat_map[book["category"]],
            "category": book["category"],
            "totalCopies": total,
            "availableCopies": available,
        }
        res = database.books.insert_one(doc)
        book_map[isbn] = res.inserted_id

    # 3. Insert members (with secure hashed passwords for Student Portal login)
    student_pw_hash = generate_password_hash(DEFAULT_STUDENT_PASSWORD)
    member_map: dict[str, object] = {}
    for member in SAMPLE_MEMBERS:
        doc = dict(member)
        doc["passwordHash"] = student_pw_hash
        doc["role"] = "student"
        doc["bio"] = f"Reader in {member.get('department', 'General Studies')}."
        res = database.members.insert_one(doc)
        member_map[member["registrationNo"]] = res.inserted_id

    # 3b. Insert default administrator account
    database.admins.insert_one(
        {
            "name": "Elena Vance",
            "email": DEFAULT_ADMIN_EMAIL,
            "passwordHash": generate_password_hash(DEFAULT_ADMIN_PASSWORD),
            "role": "admin",
            "title": "Chief Librarian",
            "phone": "0300-9900112",
            "bio": "Overseeing digital collections, circulation policy, and member services.",
            "createdAt": datetime.now(),
        }
    )

    # 4. Insert borrowRecords
    borrow_docs = []
    for reg_no, isbn, issue_str, status, return_offset in SAMPLE_BORROWS:
        issue_dt = datetime.fromisoformat(issue_str)
        due_dt = issue_dt + timedelta(days=14)
        return_dt = issue_dt + timedelta(days=return_offset) if return_offset is not None else None
        borrow_docs.append(
            {
                "memberId": member_map[reg_no],
                "bookId": book_map[isbn],
                "issueDate": issue_dt,
                "dueDate": due_dt,
                "returnDate": return_dt,
                "status": status,
            }
        )
    database.borrowRecords.insert_many(borrow_docs)

    summary = {
        "seeded": True,
        "categories": len(cat_map),
        "books": len(book_map),
        "members": len(member_map),
        "borrowRecords": len(borrow_docs),
        "currentlyIssued": sum(active_by_isbn.values()),
    }
    print(
        f"[+] Seeded {summary['categories']} categories, {summary['books']} books, "
        f"{summary['members']} members, and {summary['borrowRecords']} borrow records "
        f"({summary['currentlyIssued']} currently issued)."
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed LibraTrack sample data.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Reset collections, reapply validators & indexes, and insert fresh sample data.",
    )
    args = parser.parse_args()
    seed_database(force=args.force)


if __name__ == "__main__":
    main()
