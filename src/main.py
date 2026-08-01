"""FastAPI Main Application for Smart Expense Tracker API.

This module initializes the FastAPI app, registers HTTP routes, and handles
request validation and response formatting.
"""

from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query, status
from src.crud import (
    calculate_total_expenses,
    create_expense,
    delete_expense,
    get_expenses,
)
from src.models import (
    Expense,
    ExpenseCreate,
    ExpenseTotalResponse,
    MessageResponse,
)

app = FastAPI(
    title="Smart Expense Tracker API",
    description="A simple, production-quality REST API for tracking personal expenses stored in a local JSON database.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.post(
    "/expenses",
    response_model=Expense,
    status_code=status.HTTP_201_CREATED,
    tags=["Expenses"],
    summary="Add a new expense",
    description="Create and persist a new expense entry after validating title, amount (> 0), category, and date.",
)
def add_expense_endpoint(expense: ExpenseCreate) -> Expense:
    """Create a new expense item.

    Args:
        expense (ExpenseCreate): Input payload containing expense details.

    Returns:
        Expense: The newly created expense object including assigned ID.
    """
    return create_expense(expense)


@app.get(
    "/expenses",
    response_model=List[Expense],
    status_code=status.HTTP_200_OK,
    tags=["Expenses"],
    summary="View all expenses or filter by category",
    description="Retrieve all stored expenses. Optionally filter by category query parameter.",
)
def list_expenses_endpoint(
    category: Optional[str] = Query(
        None,
        description="Filter expenses by category name (case-insensitive)",
        examples=["Food"],
    )
) -> List[Expense]:
    """Get list of expenses.

    Args:
        category (Optional[str]): Category query filter.

    Returns:
        List[Expense]: List of expenses matching criteria.
    """
    return get_expenses(category=category)


@app.get(
    "/expenses/total",
    response_model=ExpenseTotalResponse,
    status_code=status.HTTP_200_OK,
    tags=["Expenses"],
    summary="Calculate total expenses",
    description="Calculate the total sum of expenses, overall or filtered by category.",
)
def calculate_total_endpoint(
    category: Optional[str] = Query(
        None,
        description="Category filter to calculate total for",
        examples=["Food"],
    )
) -> ExpenseTotalResponse:
    """Calculate total expenses.

    Args:
        category (Optional[str]): Optional category to aggregate total for.

    Returns:
        ExpenseTotalResponse: Object containing total amount, item count, and applied category filter.
    """
    return calculate_total_expenses(category=category)


@app.delete(
    "/expenses/{id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    tags=["Expenses"],
    summary="Delete an expense",
    description="Delete an expense record by its unique ID. Returns 404 if expense does not exist.",
)
def delete_expense_endpoint(id: str) -> MessageResponse:
    """Delete an expense item by ID.

    Args:
        id (str): Unique UUID string of the expense item.

    Returns:
        MessageResponse: Success message and deleted ID upon successful deletion.

    Raises:
        HTTPException: 404 status code if expense is not found.
    """
    success = delete_expense(id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Expense with ID '{id}' not found.",
        )
    return MessageResponse(
        message="Expense deleted successfully.",
        id=id,
    )
