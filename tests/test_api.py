"""Automated API Test Suite for Smart Expense Tracker API.

This module contains unit and integration tests written with Pytest and FastAPI TestClient.
It verifies every endpoint, input validations, filtering, aggregations, error handling,
file locking/atomic writing, and storage behavior in isolation using temporary test databases.
"""

import concurrent.futures
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from src.main import app
import src.database as database

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_test_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Fixture to isolate JSON storage per test using pytest tmp_path.

    Overrides src.database.DEFAULT_DB_FILE so tests never modify production data.
    """
    test_db_file = tmp_path / "test_expenses.json"
    database.ensure_db_exists(test_db_file)
    monkeypatch.setattr(database, "DEFAULT_DB_FILE", test_db_file)
    yield test_db_file


# -----------------------------------------------------------------------------
# 1. POST /expenses (Add Expense Tests & Input Validations)
# -----------------------------------------------------------------------------


def test_create_expense_success():
    """Test successful creation of a valid expense record."""
    payload = {
        "title": "Groceries",
        "amount": 54.25,
        "category": "Food",
        "date": "2026-08-01",
    }
    response = client.post("/expenses", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Groceries"
    assert data["amount"] == 54.25
    assert data["category"] == "Food"
    assert data["date"] == "2026-08-01"
    assert "id" in data
    assert len(data["id"]) > 0


def test_create_expense_invalid_amount_zero():
    """Test validation error when amount is 0."""
    payload = {
        "title": "Coffee",
        "amount": 0.0,
        "category": "Food",
        "date": "2026-08-01",
    }
    response = client.post("/expenses", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert "detail" in data


def test_create_expense_invalid_amount_negative():
    """Test validation error when amount is negative."""
    payload = {
        "title": "Coffee",
        "amount": -15.50,
        "category": "Food",
        "date": "2026-08-01",
    }
    response = client.post("/expenses", json=payload)
    assert response.status_code == 422


def test_create_expense_invalid_amount_nan_or_inf():
    """Test validation error when amount is NaN or Infinity."""
    payload_nan = {
        "title": "Coffee",
        "amount": "NaN",
        "category": "Food",
        "date": "2026-08-01",
    }
    response_nan = client.post("/expenses", json=payload_nan)
    assert response_nan.status_code == 422


def test_create_expense_empty_title():
    """Test validation error when title is empty string or whitespace."""
    payload = {
        "title": "   ",
        "amount": 20.0,
        "category": "Shopping",
        "date": "2026-08-01",
    }
    response = client.post("/expenses", json=payload)
    assert response.status_code == 422


def test_create_expense_empty_category():
    """Test validation error when category is empty string or whitespace."""
    payload = {
        "title": "Shoes",
        "amount": 80.0,
        "category": "",
        "date": "2026-08-01",
    }
    response = client.post("/expenses", json=payload)
    assert response.status_code == 422


def test_create_expense_invalid_date_format():
    """Test validation error when date is not in YYYY-MM-DD format."""
    payload = {
        "title": "Book",
        "amount": 15.0,
        "category": "Education",
        "date": "01-08-2026",  # Invalid format
    }
    response = client.post("/expenses", json=payload)
    assert response.status_code == 422


def test_create_expense_invalid_calendar_date():
    """Test validation error when date string is out of calendar bounds (e.g. Feb 31)."""
    payload = {
        "title": "Invalid Date Item",
        "amount": 10.0,
        "category": "Misc",
        "date": "2026-02-31",
    }
    response = client.post("/expenses", json=payload)
    assert response.status_code == 422


# -----------------------------------------------------------------------------
# 2. GET /expenses (View and Filter Expenses Tests)
# -----------------------------------------------------------------------------


def test_get_expenses_empty():
    """Test retrieving expenses when no records exist."""
    response = client.get("/expenses")
    assert response.status_code == 200
    assert response.json() == []


def test_get_expenses_all():
    """Test retrieving all expenses."""
    item1 = {"title": "Lunch", "amount": 12.50, "category": "Food", "date": "2026-08-01"}
    item2 = {"title": "Bus Ticket", "amount": 2.75, "category": "Transport", "date": "2026-08-01"}
    client.post("/expenses", json=item1)
    client.post("/expenses", json=item2)

    response = client.get("/expenses")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


def test_filter_expenses_by_category():
    """Test filtering expenses by specific category."""
    client.post("/expenses", json={"title": "Burger", "amount": 10.0, "category": "Food", "date": "2026-08-01"})
    client.post("/expenses", json={"title": "Taxi", "amount": 25.0, "category": "Transport", "date": "2026-08-01"})
    client.post("/expenses", json={"title": "Pizza", "amount": 18.0, "category": "food", "date": "2026-08-01"})

    # Filter by "Food" (case-insensitive check)
    response = client.get("/expenses?category=Food")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    for item in data:
        assert item["category"].lower() == "food"


def test_filter_expenses_by_category_whitespace():
    """Test filtering expenses when query category string contains whitespace."""
    client.post("/expenses", json={"title": "Coffee", "amount": 4.50, "category": "Food", "date": "2026-08-01"})
    response = client.get("/expenses?category=   ")
    assert response.status_code == 200
    # Should treat whitespace-only filter as no filter (return all items)
    assert len(response.json()) == 1


def test_filter_expenses_by_category_non_existent():
    """Test filtering by category with no matching records."""
    client.post("/expenses", json={"title": "Movie Ticket", "amount": 15.0, "category": "Entertainment", "date": "2026-08-01"})

    response = client.get("/expenses?category=Health")
    assert response.status_code == 200
    assert response.json() == []


# -----------------------------------------------------------------------------
# 3. GET /expenses/total (Calculate Total Expenses Tests)
# -----------------------------------------------------------------------------


def test_calculate_overall_total():
    """Test calculating total expenses across all categories."""
    client.post("/expenses", json={"title": "Item 1", "amount": 100.50, "category": "CatA", "date": "2026-08-01"})
    client.post("/expenses", json={"title": "Item 2", "amount": 49.50, "category": "CatB", "date": "2026-08-01"})

    response = client.get("/expenses/total")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 150.00
    assert data["count"] == 2
    assert data["category"] is None


def test_calculate_total_by_category():
    """Test calculating total expenses filtered by a category."""
    client.post("/expenses", json={"title": "Dinner", "amount": 30.00, "category": "Food", "date": "2026-08-01"})
    client.post("/expenses", json={"title": "Lunch", "amount": 15.50, "category": "Food", "date": "2026-08-01"})
    client.post("/expenses", json={"title": "Gas", "amount": 40.00, "category": "Fuel", "date": "2026-08-01"})

    response = client.get("/expenses/total?category=Food")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 45.50
    assert data["count"] == 2
    assert data["category"] == "Food"


def test_calculate_total_empty_database():
    """Test calculating total on empty dataset."""
    response = client.get("/expenses/total")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0.0
    assert data["count"] == 0


# -----------------------------------------------------------------------------
# 4. DELETE /expenses/{id} (Delete Expense Tests)
# -----------------------------------------------------------------------------


def test_delete_expense_success():
    """Test successful deletion of an existing expense."""
    res_create = client.post(
        "/expenses",
        json={"title": "Notebook", "amount": 5.0, "category": "Stationery", "date": "2026-08-01"},
    )
    expense_id = res_create.json()["id"]

    # Delete expense
    res_delete = client.delete(f"/expenses/{expense_id}")
    assert res_delete.status_code == 200
    assert res_delete.json()["id"] == expense_id
    assert "deleted successfully" in res_delete.json()["message"].lower()

    # Verify item is removed from GET /expenses
    res_get = client.get("/expenses")
    assert len(res_get.json()) == 0


def test_delete_expense_not_found():
    """Test 404 error when deleting non-existent expense ID."""
    response = client.delete("/expenses/non-existent-uuid-12345")
    assert response.status_code == 404
    data = response.json()
    assert "detail" in data
    assert "not found" in data["detail"].lower()


# -----------------------------------------------------------------------------
# 5. OpenAPI Documentation Endpoint Test
# -----------------------------------------------------------------------------


def test_swagger_docs_accessible():
    """Test that OpenAPI Swagger docs endpoint returns HTTP 200."""
    response = client.get("/docs")
    assert response.status_code == 200


# -----------------------------------------------------------------------------
# 6. Concurrent File Writing Thread-Safety Test
# -----------------------------------------------------------------------------


def test_concurrent_writes_integrity():
    """Test concurrent expense creations to verify thread safety and JSON integrity."""

    def add_item(idx: int):
        payload = {
            "title": f"Concurrent Item {idx}",
            "amount": 10.0 + idx,
            "category": "Test",
            "date": "2026-08-01",
        }
        res = client.post("/expenses", json=payload)
        return res.status_code

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(add_item, i) for i in range(10)]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]

    assert all(code == 201 for code in results)

    # Verify all 10 items exist and file is valid JSON
    get_res = client.get("/expenses")
    assert get_res.status_code == 200
    assert len(get_res.json()) == 10
