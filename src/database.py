"""Database file handling utilities for Smart Expense Tracker API.

This module manages thread-safe and atomic read/write operations to the local JSON storage
(`expenses.json`). No SQL or external database engine is used.
"""

import json
import os
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional

# Default path to expenses.json located in the project root directory
DEFAULT_DB_FILE = Path(__file__).resolve().parent.parent / "expenses.json"

# Process-level reentrant lock for thread safety during file I/O operations
_db_lock = threading.RLock()


def ensure_db_exists(file_path: Optional[Path] = None) -> Path:
    """Ensure the JSON database file exists and contains a valid JSON list.

    Args:
        file_path (Optional[Path]): Target path for JSON file. Defaults to DEFAULT_DB_FILE.

    Returns:
        Path: Resolved target file path.
    """
    target_path = file_path or DEFAULT_DB_FILE
    with _db_lock:
        if not target_path.exists():
            target_path.parent.mkdir(parents=True, exist_ok=True)
            _write_expenses_raw_unlocked([], target_path)
    return target_path


def _read_expenses_unlocked(target_path: Path) -> List[Dict[str, Any]]:
    """Internal read routine assuming _db_lock is already acquired."""
    if not target_path.exists():
        target_path.parent.mkdir(parents=True, exist_ok=True)
        _write_expenses_raw_unlocked([], target_path)
        return []
    try:
        with open(target_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            return []
    except (json.JSONDecodeError, FileNotFoundError):
        _write_expenses_raw_unlocked([], target_path)
        return []


def _write_expenses_raw_unlocked(
    data: List[Dict[str, Any]], target_path: Path
) -> None:
    """Internal atomic write routine assuming _db_lock is already acquired."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    temp_file = target_path.with_suffix(
        f".tmp_{os.getpid()}_{threading.get_ident()}"
    )
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(temp_file, target_path)


def read_expenses_raw(file_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Read and parse all expense items from the JSON database file.

    Args:
        file_path (Optional[Path]): Custom database file path for testing.

    Returns:
        List[Dict[str, Any]]: List of expense dictionary records.
    """
    target_path = ensure_db_exists(file_path)
    with _db_lock:
        return _read_expenses_unlocked(target_path)


def write_expenses_raw(
    data: List[Dict[str, Any]], file_path: Optional[Path] = None
) -> None:
    """Write expense dictionary records atomically to the JSON database file.

    Args:
        data (List[Dict[str, Any]]): List of expense dictionary records to store.
        file_path (Optional[Path]): Custom database file path for testing.
    """
    target_path = file_path or DEFAULT_DB_FILE
    with _db_lock:
        _write_expenses_raw_unlocked(data, target_path)


@contextmanager
def db_transaction(
    file_path: Optional[Path] = None,
) -> Generator[List[Dict[str, Any]], None, None]:
    """Context manager for atomic read-modify-write database transactions.

    Guarantees thread safety and atomic persistence across entire CRUD operations.

    Args:
        file_path (Optional[Path]): Custom database file path for testing.

    Yields:
        List[Dict[str, Any]]: In-memory mutable list of expense dictionary records.
    """
    target_path = ensure_db_exists(file_path)
    with _db_lock:
        expenses = _read_expenses_unlocked(target_path)
        yield expenses
        _write_expenses_raw_unlocked(expenses, target_path)
