"""Initialize the LibraTrack MongoDB database, collections, and schema validation rules.

Usage:
    python -m db.setup_db
    python -m db.setup_db --reset   # Drops existing collections before recreating
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pymongo.database import Database
from db.connection import get_db

COLLECTION_VALIDATORS: dict[str, dict] = {
    "categories": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["name"],
            "properties": {
                "name": {
                    "bsonType": "string",
                    "minLength": 1,
                    "description": "Category name must be a non-empty string.",
                },
                "description": {
                    "bsonType": "string",
                    "description": "Optional category description.",
                },
            },
        }
    },
    "books": {
        "$and": [
            {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": [
                        "title",
                        "author",
                        "ISBN",
                        "categoryId",
                        "totalCopies",
                        "availableCopies",
                    ],
                    "properties": {
                        "title": {
                            "bsonType": "string",
                            "minLength": 1,
                            "description": "Book title must be a non-empty string.",
                        },
                        "author": {
                            "bsonType": "string",
                            "minLength": 1,
                            "description": "Author name must be a non-empty string.",
                        },
                        "ISBN": {
                            "bsonType": "string",
                            "minLength": 1,
                            "description": "ISBN must be a non-empty string.",
                        },
                        "categoryId": {
                            "bsonType": "objectId",
                            "description": "Reference to categories._id.",
                        },
                        "category": {
                            "bsonType": "string",
                            "description": "Denormalized category name for convenient display.",
                        },
                        "totalCopies": {
                            "bsonType": ["int", "long"],
                            "minimum": 0,
                            "description": "Total copies must be a non-negative integer.",
                        },
                        "availableCopies": {
                            "bsonType": ["int", "long"],
                            "minimum": 0,
                            "description": "Available copies must be a non-negative integer.",
                        },
                    },
                }
            },
            {
                "$expr": {
                    "$lte": ["$availableCopies", "$totalCopies"],
                }
            },
        ]
    },
    "members": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["name", "registrationNo", "email"],
            "properties": {
                "name": {
                    "bsonType": "string",
                    "minLength": 1,
                    "description": "Member full name must be a non-empty string.",
                },
                "registrationNo": {
                    "bsonType": "string",
                    "minLength": 1,
                    "description": "Student/staff registration number must be a non-empty string.",
                },
                "email": {
                    "bsonType": "string",
                    "minLength": 3,
                    "pattern": "^.+@.+\\..+$",
                    "description": "Member email must be a valid email address string.",
                },
                "department": {
                    "bsonType": "string",
                    "description": "Academic department of the member.",
                },
                "phone": {
                    "bsonType": "string",
                    "description": "Contact phone number.",
                },
                "passwordHash": {
                    "bsonType": "string",
                    "description": "Salted cryptographic password hash for borrower sign-in.",
                },
                "role": {
                    "enum": ["student"],
                    "description": "Account role for borrower portal access.",
                },
                "bio": {
                    "bsonType": "string",
                    "description": "Optional borrower reading profile bio.",
                },
            },
        }
    },
    "admins": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["name", "email", "passwordHash", "role"],
            "properties": {
                "name": {
                    "bsonType": "string",
                    "minLength": 1,
                    "description": "Administrator display name.",
                },
                "email": {
                    "bsonType": "string",
                    "minLength": 3,
                    "pattern": "^.+@.+\\..+$",
                    "description": "Administrator login email.",
                },
                "passwordHash": {
                    "bsonType": "string",
                    "minLength": 10,
                    "description": "Salted cryptographic password hash.",
                },
                "role": {
                    "enum": ["admin"],
                    "description": "Administrator role identifier.",
                },
                "title": {
                    "bsonType": "string",
                    "description": "Job title (e.g., Chief Librarian).",
                },
                "phone": {
                    "bsonType": "string",
                    "description": "Contact phone number.",
                },
                "bio": {
                    "bsonType": "string",
                    "description": "Short profile biography.",
                },
                "createdAt": {
                    "bsonType": "date",
                    "description": "Account creation timestamp.",
                },
            },
        }
    },
    "borrowRecords": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["memberId", "bookId", "issueDate", "dueDate", "status"],
            "properties": {
                "memberId": {
                    "bsonType": "objectId",
                    "description": "Reference to members._id.",
                },
                "bookId": {
                    "bsonType": "objectId",
                    "description": "Reference to books._id.",
                },
                "issueDate": {
                    "bsonType": "date",
                    "description": "Timestamp when the book was issued.",
                },
                "dueDate": {
                    "bsonType": "date",
                    "description": "Due date for returning the book.",
                },
                "returnDate": {
                    "bsonType": ["date", "null"],
                    "description": "Return timestamp (null while still issued).",
                },
                "status": {
                    "enum": ["Issued", "Returned"],
                    "description": "Status must be either 'Issued' or 'Returned'.",
                },
            },
        }
    },
}


def setup_database(db: Database | None = None, reset: bool = False) -> None:
    """Create collections and apply strict MongoDB schema validation rules."""
    database = db if db is not None else get_db()
    existing = set(database.list_collection_names())

    if reset:
        for coll_name in COLLECTION_VALIDATORS:
            if coll_name in existing:
                database.drop_collection(coll_name)
                print(f"[-] Dropped existing collection: {coll_name}")
        existing = set(database.list_collection_names())

    for coll_name, validator in COLLECTION_VALIDATORS.items():
        if coll_name not in existing:
            database.create_collection(
                coll_name,
                validator=validator,
                validationLevel="strict",
                validationAction="error",
            )
            print(f"[+] Created collection '{coll_name}' with strict validation.")
        else:
            database.command(
                "collMod",
                coll_name,
                validator=validator,
                validationLevel="strict",
                validationAction="error",
            )
            print(f"[~] Updated validation rules on existing collection '{coll_name}'.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Setup LibraTrack collections and validators.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Drop existing LibraTrack collections before recreating them.",
    )
    args = parser.parse_args()
    setup_database(reset=args.reset)
    print("Database setup complete.")


if __name__ == "__main__":
    main()
