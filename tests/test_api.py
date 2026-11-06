"""test_api.py - Comprehensive tests for Flask REST API endpoints."""

import json
import os
import tempfile
import unittest

from app import app


class TestExpenseTrackerAPI(unittest.TestCase):

    def setUp(self):
        # Configure app for testing
        app.config["TESTING"] = True
        self.client = app.test_client()

        # Temporary file for isolated test data
        self.temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
        self.temp_file.close()

        with open(self.temp_file.name, "w", encoding="utf-8") as f:
            json.dump([], f)

        app.config["DATA_FILE"] = self.temp_file.name

    def tearDown(self):
        if os.path.exists(self.temp_file.name):
            os.remove(self.temp_file.name)

    def test_get_index_page(self):
        """Test GET / renders dashboard HTML."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Expense Tracker 2.0", response.data)

    def test_get_empty_transactions(self):
        """Test GET /api/transactions returns empty list initially."""
        response = self.client.get("/api/transactions")
        self.assertEqual(response.status_code, 200)
        json_data = response.get_json()
        self.assertTrue(json_data["success"])
        self.assertEqual(json_data["count"], 0)
        self.assertEqual(json_data["data"], [])

    def test_create_valid_transaction(self):
        """Test POST /api/transactions with valid payload returns 201 Created."""
        payload = {
            "title": "Freelance Web Project",
            "type": "income",
            "category": "Freelance",
            "amount": 850.00,
            "date": "2026-11-05",
            "notes": "Client milestone 1"
        }
        response = self.client.post(
            "/api/transactions",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 201)
        json_data = response.get_json()
        self.assertTrue(json_data["success"])
        self.assertIn("id", json_data["data"])
        self.assertEqual(json_data["data"]["title"], "Freelance Web Project")
        self.assertEqual(json_data["data"]["amount"], 850.00)

    def test_create_transaction_non_json_body(self):
        """Test POST /api/transactions with non-JSON body returns 400."""
        response = self.client.post(
            "/api/transactions",
            data="Not valid json",
            content_type="text/plain"
        )
        self.assertEqual(response.status_code, 400)
        json_data = response.get_json()
        self.assertFalse(json_data["success"])
        self.assertIn("must be valid JSON", json_data["error"])

    def test_create_transaction_missing_fields(self):
        """Test POST /api/transactions with missing title returns 400."""
        payload = {
            "type": "expense",
            "category": "Food",
            "amount": 25.00,
            "date": "2026-11-06"
        }
        response = self.client.post(
            "/api/transactions",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        json_data = response.get_json()
        self.assertFalse(json_data["success"])
        self.assertIn("Title is required", json_data["error"])

    def test_create_transaction_negative_amount(self):
        """Test POST /api/transactions with negative amount returns 400."""
        payload = {
            "title": "Gym",
            "type": "expense",
            "category": "Fitness",
            "amount": -40.00,
            "date": "2026-11-06"
        }
        response = self.client.post(
            "/api/transactions",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        json_data = response.get_json()
        self.assertFalse(json_data["success"])
        self.assertIn("Amount must be a positive number", json_data["error"])

    def test_create_transaction_invalid_date(self):
        """Test POST /api/transactions with invalid date format returns 400."""
        payload = {
            "title": "Books",
            "type": "expense",
            "category": "Education",
            "amount": 29.99,
            "date": "11/06/2026"
        }
        response = self.client.post(
            "/api/transactions",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        json_data = response.get_json()
        self.assertFalse(json_data["success"])
        self.assertIn("YYYY-MM-DD", json_data["error"])

    def test_get_summary(self):
        """Test GET /api/summary returns correct calculations."""
        # Add income: 2000
        self.client.post(
            "/api/transactions",
            data=json.dumps({
                "title": "Salary",
                "type": "income",
                "category": "Salary",
                "amount": 2000.00,
                "date": "2026-11-01"
            }),
            content_type="application/json"
        )

        # Add expense: 450
        self.client.post(
            "/api/transactions",
            data=json.dumps({
                "title": "Rent Share",
                "type": "expense",
                "category": "Housing",
                "amount": 450.00,
                "date": "2026-11-02"
            }),
            content_type="application/json"
        )

        response = self.client.get("/api/summary")
        self.assertEqual(response.status_code, 200)
        json_data = response.get_json()
        self.assertTrue(json_data["success"])
        summary = json_data["data"]
        self.assertEqual(summary["total_income"], 2000.00)
        self.assertEqual(summary["total_expenses"], 450.00)
        self.assertEqual(summary["balance"], 1550.00)
        self.assertEqual(summary["transaction_count"], 2)

    def test_delete_existing_and_nonexistent_transaction(self):
        """Test DELETE /api/transactions/<id> for valid and invalid IDs."""
        # Create a transaction
        post_res = self.client.post(
            "/api/transactions",
            data=json.dumps({
                "title": "Lunch",
                "type": "expense",
                "category": "Food",
                "amount": 15.50,
                "date": "2026-11-06"
            }),
            content_type="application/json"
        )
        tx_id = post_res.get_json()["data"]["id"]

        # 1. Delete successfully
        del_res = self.client.delete(f"/api/transactions/{tx_id}")
        self.assertEqual(del_res.status_code, 200)
        self.assertTrue(del_res.get_json()["success"])

        # 2. Delete again -> should return 404 Not Found
        del_res2 = self.client.delete(f"/api/transactions/{tx_id}")
        self.assertEqual(del_res2.status_code, 404)
        self.assertFalse(del_res2.get_json()["success"])

    def test_404_handler(self):
        """Test non-existent endpoint returns consistent 404 JSON."""
        response = self.client.get("/api/unknown_endpoint")
        self.assertEqual(response.status_code, 404)
        json_data = response.get_json()
        self.assertFalse(json_data["success"])
        self.assertIn("not found", json_data["error"].lower())


if __name__ == "__main__":
    unittest.main()

