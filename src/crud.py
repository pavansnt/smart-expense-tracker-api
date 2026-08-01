"""CRUD operations and business logic for Smart Expense Tracker API.

This module isolates business logic, managing expense creation, retrieval,
filtering, calculation, and deletion.
"""

from pathlib import Path
from typing import List, Optional
from src.database import db_transaction, read_expenses_raw
from src.models import Expense, ExpenseCreate, ExpenseTotalResponse
from src.utils import generate_id


def create_expense(
    expense_in: ExpenseCreate, db_path: Optional[Path] = None
) -> Expense:
    """Create a new expense item and persist it to JSON storage atomically.

    Args:
        expense_in (ExpenseCreate): Validated expense input payload.
        db_path (Optional[Path]): Optional database file path override.

    Returns:
        Expense: Created expense record with assigned UUID.
    """
    expense_dict = expense_in.model_dump()
    expense_dict["id"] = generate_id()

    # Use atomic transaction block for thread-safe read-modify-write
    with db_transaction(db_path) as expenses:
        expenses.append(expense_dict)

    return Expense(**expense_dict)


def get_expenses(
    category: Optional[str] = None, db_path: Optional[Path] = None
) -> List[Expense]:
    """Retrieve all expenses, optionally filtered by category.

    Args:
        category (Optional[str]): Optional category string to filter by (case-insensitive).
        db_path (Optional[Path]): Optional database file path override.

    Returns:
        List[Expense]: List of matching expense records.
    """
    raw_expenses = read_expenses_raw(db_path)

    if category and category.strip():
        target_cat = category.strip().lower()
        raw_expenses = [
            e for e in raw_expenses if e.get("category", "").strip().lower() == target_cat
        ]

    return [Expense(**e) for e in raw_expenses]


def calculate_total_expenses(
    category: Optional[str] = None, db_path: Optional[Path] = None
) -> ExpenseTotalResponse:
    """Calculate the total expense amount, overall or filtered by category.

    Args:
        category (Optional[str]): Optional category name to aggregate for.
        db_path (Optional[Path]): Optional database file path override.

    Returns:
        ExpenseTotalResponse: Aggregated sum, category filter, and count of matching items.
    """
    filtered_expenses = get_expenses(category=category, db_path=db_path)
    total_amount = sum(e.amount for e in filtered_expenses)
    clean_category = category.strip() if (category and category.strip()) else None

    return ExpenseTotalResponse(
        total=round(total_amount, 2),
        category=clean_category,
        count=len(filtered_expenses),
    )


def delete_expense(
    expense_id: str, db_path: Optional[Path] = None
) -> bool:
    """Delete an expense record by its unique ID atomically.

    Args:
        expense_id (str): UUID string of the expense to delete.
        db_path (Optional[Path]): Optional database file path override.

    Returns:
        bool: True if the expense existed and was deleted; False if not found.
    """
    deleted = False
    with db_transaction(db_path) as expenses:
        initial_length = len(expenses)
        expenses[:] = [e for e in expenses if e.get("id") != expense_id]
        if len(expenses) < initial_length:
            deleted = True

    return deleted
