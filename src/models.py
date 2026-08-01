"""Pydantic data models and schemas for Smart Expense Tracker API.

This module defines request and response models with strict validations
for expense data structures.
"""

import math
from datetime import date as DateType
from typing import Optional, Union
from pydantic import BaseModel, Field, field_validator


class ExpenseBase(BaseModel):
    """Base schema for expense data with strict field validations."""

    title: str = Field(
        ...,
        description="Title or description of the expense",
        examples=["Groceries"],
    )
    amount: float = Field(
        ...,
        description="Expense amount, must be strictly greater than 0",
        examples=[45.50],
    )
    category: str = Field(
        ...,
        description="Expense category",
        examples=["Food"],
    )
    date: Union[DateType, str] = Field(
        ...,
        description="Date of the expense in YYYY-MM-DD format",
        examples=["2026-08-01"],
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        """Ensure title is not empty or just whitespace."""
        stripped = v.strip()
        if not stripped:
            raise ValueError("title cannot be empty.")
        return stripped

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: float) -> float:
        """Ensure amount is strictly greater than 0 and not NaN or Infinity."""
        if math.isnan(v) or math.isinf(v) or v <= 0:
            raise ValueError("amount must be a valid number greater than 0.")
        return round(v, 2)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        """Ensure category is not empty or just whitespace."""
        stripped = v.strip()
        if not stripped:
            raise ValueError("category cannot be empty.")
        return stripped

    @field_validator("date")
    @classmethod
    def validate_date(cls, v: Union[DateType, str]) -> str:
        """Ensure date is provided in valid YYYY-MM-DD format."""
        from src.utils import parse_date_input

        try:
            return parse_date_input(v)
        except ValueError as err:
            raise ValueError(str(err))


class ExpenseCreate(ExpenseBase):
    """Schema for creating a new expense."""

    pass


class Expense(ExpenseBase):
    """Schema representing a stored expense record with a unique ID."""

    id: str = Field(
        ...,
        description="Unique identifier (UUID) for the expense",
        examples=["c14e4b50-32b5-4b36-a36e-d30e3bb45f8e"],
    )
    date: str = Field(
        ...,
        description="Validated ISO date string (YYYY-MM-DD)",
        examples=["2026-08-01"],
    )


class ExpenseTotalResponse(BaseModel):
    """Response schema for expense total calculations."""

    total: float = Field(
        ...,
        description="Calculated sum of expenses",
        examples=[125.75],
    )
    category: Optional[str] = Field(
        None,
        description="Filter category if applied, or null for overall total",
        examples=["Food"],
    )
    count: int = Field(
        ...,
        description="Number of expense items included in the total",
        examples=[3],
    )


class MessageResponse(BaseModel):
    """Generic message response schema."""

    message: str = Field(
        ...,
        description="Informative message description",
        examples=["Expense deleted successfully."],
    )
    id: Optional[str] = Field(
        None,
        description="Target item ID if applicable",
        examples=["c14e4b50-32b5-4b36-a36e-d30e3bb45f8e"],
    )
