"""app.py - Flask Web Server and REST API for Expense Tracker 2.0.

This file serves as the web controller layer:
- Serves the frontend template at GET /
- Exposes RESTful API endpoints for transactions and financial summaries
- Handles HTTP request parsing, status codes, and error formatting
- Delegates all business logic and data persistence to tracker.py
"""

from flask import Flask, jsonify, render_template, request

import tracker

# Initialize the Flask application
app = Flask(__name__)


def get_data_filepath() -> str:
    """Helper to retrieve the configured data file path.

    Allows unit and integration tests to override the storage path
    using app.config['DATA_FILE'] without affecting production data.
    """
    return app.config.get("DATA_FILE", tracker.DATA_FILE)


# ============================================================================
# Front-end Route
# ============================================================================


@app.route("/", methods=["GET"])
def index():
    """Renders the main dashboard page."""
    return render_template("index.html")


# ============================================================================
# REST API Routes
# ============================================================================


@app.route("/api/transactions", methods=["GET"])
def get_transactions():
    """Retrieves all transactions, sorted newest first.

    Response (200 OK):
    {
        "success": true,
        "count": 5,
        "data": [...]
    }
    """
    try:
        transactions = tracker.get_all_transactions(filepath=get_data_filepath())
        return jsonify({
            "success": True,
            "count": len(transactions),
            "data": transactions
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Failed to retrieve transactions: {str(e)}"
        }), 500


@app.route("/api/transactions", methods=["POST"])
def create_transaction():
    """Accepts JSON payload, validates fields, and records a new transaction.

    Expected JSON Body:
    {
        "title": "Grocery Shopping",
        "type": "expense",
        "category": "Food",
        "amount": 75.50,
        "date": "2026-11-06",
        "notes": "Weekly essentials"  (optional)
    }

    Responses:
    - 201 Created: Transaction saved successfully
    - 400 Bad Request: Invalid JSON, missing fields, or validation failed
    - 500 Internal Server Error: Unexpected error
    """
    # 1. Verify JSON body was sent
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({
            "success": False,
            "error": "Request body must be valid JSON."
        }), 400

    # 2. Delegate validation and creation to tracker.py
    try:
        new_transaction = tracker.add_transaction(data, filepath=get_data_filepath())
        return jsonify({
            "success": True,
            "message": "Transaction added successfully.",
            "data": new_transaction
        }), 201
    except ValueError as val_err:
        # Client validation error (e.g., negative amount, bad date, missing title)
        return jsonify({
            "success": False,
            "error": str(val_err)
        }), 400
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"An unexpected error occurred: {str(e)}"
        }), 500


@app.route("/api/transactions/<tx_id>", methods=["DELETE"])
def remove_transaction(tx_id: str):
    """Deletes a specific transaction by its unique ID.

    Responses:
    - 200 OK: Transaction deleted
    - 404 Not Found: Transaction ID does not exist
    - 500 Internal Server Error: Unexpected failure
    """
    try:
        deleted = tracker.delete_transaction(tx_id, filepath=get_data_filepath())
        if not deleted:
            return jsonify({
                "success": False,
                "error": f"Transaction with ID '{tx_id}' was not found."
            }), 404

        return jsonify({
            "success": True,
            "message": f"Transaction '{tx_id}' deleted successfully."
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Failed to delete transaction: {str(e)}"
        }), 500


@app.route("/api/summary", methods=["GET"])
def get_summary():
    """Retrieves financial totals and calculated balance.

    Response (200 OK):
    {
        "success": true,
        "data": {
            "total_income": 3500.00,
            "total_expenses": 1200.50,
            "balance": 2299.50,
            "transaction_count": 8
        }
    }
    """
    try:
        summary = tracker.calculate_summary(filepath=get_data_filepath())
        return jsonify({
            "success": True,
            "data": summary
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Failed to calculate summary: {str(e)}"
        }), 500


# ============================================================================
# Global HTTP Error Handlers
# ============================================================================


@app.errorhandler(404)
def not_found_handler(e):
    """Returns consistent JSON on non-existent endpoints."""
    return jsonify({
        "success": False,
        "error": "The requested resource was not found."
    }), 404


@app.errorhandler(405)
def method_not_allowed_handler(e):
    """Returns consistent JSON on unsupported HTTP methods."""
    return jsonify({
        "success": False,
        "error": "HTTP method not allowed for this endpoint."
    }), 405


# ============================================================================
# Development Server Entry Point
# ============================================================================

if __name__ == "__main__":
    app.run(debug=True, port=5000)

