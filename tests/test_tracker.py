"""test_tracker.py - Unit tests for tracker.py data operations."""

import json
import os
import tempfile
import unittest

import tracker


class TestTracker(unittest.TestCase):

    def setUp(self):
        # Create a temporary file for testing so we don't pollute real data
        self.temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
        self.temp_file.close()
        # Initialize with empty list
        with open(self.temp_file.name, "w", encoding="utf-8") as f:
            json.dump([], f)

    def tearDown(self):
        if os.path.exists(self.temp_file.name):
            os.remove(self.temp_file.name)

    def test_add_valid_transaction(self):
        tx_data = {
            "title": "Salary",
            "type": "income",
            "category": "Job",
            "amount": 2500.50,
            "date": "2026-11-01",
            "notes": "November monthly paycheck"
        }
        created = tracker.add_transaction(tx_data, filepath=self.temp_file.name)
        self.assertIn("id", created)
        self.assertEqual(len(created["id"]), 8)
        self.assertEqual(created["title"], "Salary")
        self.assertEqual(created["amount"], 2500.50)
        self.assertEqual(created["type"], "income")

        # Verify persisted
        all_txs = tracker.get_all_transactions(filepath=self.temp_file.name)
        self.assertEqual(len(all_txs), 1)
        self.assertEqual(all_txs[0]["id"], created["id"])

    def test_validation_negative_amount(self):
        tx_data = {
            "title": "Groceries",
            "type": "expense",
            "category": "Food",
            "amount": -50.0,
            "date": "2026-11-02"
        }
        with self.assertRaises(ValueError) as ctx:
            tracker.add_transaction(tx_data, filepath=self.temp_file.name)
        self.assertIn("Amount must be a positive number", str(ctx.exception))

    def test_validation_invalid_type(self):
        tx_data = {
            "title": "Stock Bonus",
            "type": "investment",  # invalid, must be income or expense
            "category": "Finance",
            "amount": 100.0,
            "date": "2026-11-02"
        }
        with self.assertRaises(ValueError) as ctx:
            tracker.add_transaction(tx_data, filepath=self.temp_file.name)
        self.assertIn("must be either 'income' or 'expense'", str(ctx.exception))

    def test_validation_invalid_date(self):
        tx_data = {
            "title": "Dinner",
            "type": "expense",
            "category": "Food",
            "amount": 45.0,
            "date": "02-11-2026"  # wrong format
        }
        with self.assertRaises(ValueError) as ctx:
            tracker.add_transaction(tx_data, filepath=self.temp_file.name)
        self.assertIn("YYYY-MM-DD", str(ctx.exception))

    def test_calculate_summary(self):
        tracker.add_transaction({
            "title": "Salary",
            "type": "income",
            "category": "Work",
            "amount": 3000.0,
            "date": "2026-11-01"
        }, filepath=self.temp_file.name)

        tracker.add_transaction({
            "title": "Rent",
            "type": "expense",
            "category": "Housing",
            "amount": 1000.0,
            "date": "2026-11-02"
        }, filepath=self.temp_file.name)

        tracker.add_transaction({
            "title": "Groceries",
            "type": "expense",
            "category": "Food",
            "amount": 250.75,
            "date": "2026-11-03"
        }, filepath=self.temp_file.name)

        summary = tracker.calculate_summary(filepath=self.temp_file.name)
        self.assertEqual(summary["total_income"], 3000.0)
        self.assertEqual(summary["total_expenses"], 1250.75)
        self.assertEqual(summary["balance"], 1749.25)
        self.assertEqual(summary["transaction_count"], 3)

    def test_delete_transaction(self):
        created = tracker.add_transaction({
            "title": "Coffee",
            "type": "expense",
            "category": "Food",
            "amount": 4.50,
            "date": "2026-11-04"
        }, filepath=self.temp_file.name)

        tx_id = created["id"]
        # Delete existing
        self.assertTrue(tracker.delete_transaction(tx_id, filepath=self.temp_file.name))
        # Ensure it is gone
        self.assertIsNone(tracker.get_transaction_by_id(tx_id, filepath=self.temp_file.name))
        # Deleting again should return False
        self.assertFalse(tracker.delete_transaction(tx_id, filepath=self.temp_file.name))


if __name__ == "__main__":
    unittest.main()

