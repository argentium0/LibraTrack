"""Demonstration: Run all 4 MongoDB Aggregation Pipelines and Print Formatted Results.

Maps to Proposal Section 11 & Evaluation Criterion 5 (Aggregation).

Usage:
    python -m demos.demo_aggregations
"""

import calendar
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.report_service import (
    report_borrowing_by_department,
    report_currently_issued,
    report_monthly_summary,
    report_most_borrowed_books,
)


def main() -> None:
    print("=" * 80)
    print("LibraTrack — MongoDB Aggregation Reports Output")
    print("=" * 80)

    # Report 1
    issued = report_currently_issued()
    print(f"\n1. Currently Issued Books ({len(issued)} active loans)")
    print("-" * 80)
    print(f"{'Book Title':<40} | {'Member':<20} | {'Due Date':<12}")
    print("-" * 80)
    for row in issued:
        print(
            f"{row['bookTitle'][:39]:<40} | {row['memberName'][:19]:<20} | "
            f"{row['dueDate'].strftime('%Y-%m-%d'):<12}"
        )

    # Report 2
    popular = report_most_borrowed_books()
    print(f"\n2. Top 5 Most Borrowed Books")
    print("-" * 80)
    print(f"{'Rank':<5} | {'Book Title':<44} | {'Category':<18} | {'Borrows':>7}")
    print("-" * 80)
    for idx, row in enumerate(popular, start=1):
        print(
            f"{idx:<5} | {row['title'][:43]:<44} | {(row.get('category') or '-')[:17]:<18} | "
            f"{row['borrowCount']:>7}"
        )

    # Report 3
    by_dept = report_borrowing_by_department()
    print(f"\n3. Borrowing by Department")
    print("-" * 80)
    print(f"{'Department':<28} | {'Issued':>8} | {'Returned':>10} | {'Total':>8}")
    print("-" * 80)
    for row in by_dept:
        print(
            f"{row['department']:<28} | {row['currentlyIssued']:>8} | "
            f"{row['returnedCount']:>10} | {row['totalBorrows']:>8}"
        )

    # Report 4
    monthly = report_monthly_summary()
    print(f"\n4. Monthly Borrowing Summary")
    print("-" * 80)
    print(f"{'Month':<20} | {'Returned':>10} | {'Active':>8} | {'Total Issues':>12}")
    print("-" * 80)
    for row in monthly:
        label = f"{calendar.month_name[row['month']]} {row['year']}"
        print(
            f"{label:<20} | {row['returnedCount']:>10} | "
            f"{row['activeCount']:>8} | {row['totalIssues']:>12}"
        )

    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()
