"""Utility functions for Smart Expense Tracker API.

This module provides helper utilities for ID generation, string sanitization,
and date handling across the application.
"""

import uuid
from datetime import date, datetime
from typing import Union


def generate_id() -> str:
    """Generate a unique UUID4 string for expense records.

    Returns:
        str: A randomly generated UUID string.
    """
    return str(uuid.uuid4())


def parse_date_input(val: Union[str, date]) -> str:
    """Validate and normalize input to a standard ISO date format string (YYYY-MM-DD).

    Args:
        val (Union[str, date]): A date object or string representation.

    Returns:
        str: Date string formatted as 'YYYY-MM-DD'.

    Raises:
        ValueError: If the string cannot be parsed into a valid date.
    """
    if isinstance(val, date):
        return val.isoformat()

    if isinstance(val, str):
        cleaned_val = val.strip()
        if not cleaned_val:
            raise ValueError("Date string cannot be empty.")
        # Parse and ensure standard format YYYY-MM-DD
        try:
            parsed_date = datetime.strptime(cleaned_val, "%Y-%m-%d").date()
            return parsed_date.isoformat()
        except ValueError:
            raise ValueError(
                f"Invalid date format '{cleaned_val}'. Must be in YYYY-MM-DD format."
            )

    raise ValueError("Invalid date value provided.")
