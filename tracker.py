"""tracker.py - Core Data Management & Business Logic for Expense Tracker 2.0.

This module is responsible for:
- Reading and writing transactions to the JSON data store.
- Validating transaction data (types, positive amounts, valid dates).
- Generating unique IDs for each transaction.
- Calculating financial summaries (total income, total expense, balance).

Keeping data logic here ensures clean separation of concerns, meaning
Flask routes only handle HTTP requests/responses, not data operations.
"""

from datetime import datetime
import json
import os
import uuid

# Base directory paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DATA_FILE = os.path.join(DATA_DIR, "expenses.json")

# Allowed transaction types
VALID_TYPES = {"income", "expense"}


def ensure_data_file_exists(filepath: str = DATA_FILE) -> None:
    """Ensures that the data directory and JSON file exist.

    If the file does not exist, it initializes it with an empty list.
    """
    directory = os.path.dirname(filepath)
    if directory and not os.path.exists(directory):
        os.makedirs(directory, exist_ok=True)

    if not os.path.exists(filepath):
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump([], f, indent=2)


def load_transactions(filepath: str = DATA_FILE) -> list[dict]:
    """Reads all transactions from the JSON file.

    Returns:
        list[dict]: List of transaction dictionaries. If file is empty
                    or invalid, returns an empty list.
    """
    ensure_data_file_exists(filepath)
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            return []
    except (json.JSONDecodeError, OSError):
        # Fallback if file was corrupted or empty
        return []


def save_transactions(transactions: list[dict], filepath: str = DATA_FILE) -> None:
    """Saves a list of transactions to the JSON file with formatting.

    Args:
        transactions: List of transaction dictionaries to save.
        filepath: Target JSON file path.
    """
    ensure_data_file_exists(filepath)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(transactions, f, indent=2, ensure_ascii=False)


def validate_transaction_data(data: dict) -> dict:
    """Validates and normalizes input data for a transaction.

    Rules:
    - Required fields: 'title', 'amount', 'type', 'category', 'date'
    - 'amount': Must be a positive number (> 0)
    - 'type': Must be 'income' or 'expense' (case-insensitive)
    - 'date': Must be in YYYY-MM-DD format
    - 'title' and 'category': Must be non-empty strings

    Args:
        data: Raw dictionary received from user or API.

    Returns:
        dict: Sanitized and type-cast transaction data.

    Raises:
        ValueError: If any validation rule is violated.
    """
    if not isinstance(data, dict):
        raise ValueError("Transaction data must be a JSON object.")

    # 1. Title / Description validation
    title = str(data.get("title", "")).strip()
    if not title:
        raise ValueError("Title is required and cannot be empty.")

    # 2. Type validation ('income' or 'expense')
    tx_type = str(data.get("type", "")).strip().lower()
    if tx_type not in VALID_TYPES:
        raise ValueError("Transaction type must be either 'income' or 'expense'.")

    # 3. Category validation
    category = str(data.get("category", "")).strip()
    if not category:
        raise ValueError("Category is required and cannot be empty.")

    # 4. Amount validation (must be positive float)
    raw_amount = data.get("amount")
    try:
        amount = float(raw_amount)
    except (TypeError, ValueError):
        raise ValueError("Amount must be a valid number.")

    if amount <= 0:
        raise ValueError("Amount must be a positive number greater than zero.")

    # 5. Date validation (YYYY-MM-DD)
    raw_date = str(data.get("date", "")).strip()
    if not raw_date:
        raise ValueError("Date is required.")
    try:
        parsed_date = datetime.strptime(raw_date, "%Y-%m-%d")
        date_str = parsed_date.strftime("%Y-%m-%d")
    except ValueError:
        raise ValueError("Date must be in YYYY-MM-DD format.")

    # Optional notes/description
    notes = str(data.get("notes", "")).strip()

    return {
        "title": title,
        "type": tx_type,
        "category": category,
        "amount": round(amount, 2),
        "date": date_str,
        "notes": notes,
    }


def add_transaction(data: dict, filepath: str = DATA_FILE) -> dict:
    """Validates, assigns an ID, and appends a new transaction.

    Args:
        data: Raw transaction payload.
        filepath: Storage file path.

    Returns:
        dict: The created transaction object including its new ID.
    """
    validated = validate_transaction_data(data)

    # Generate a unique 8-character hexadecimal ID
    new_id = uuid.uuid4().hex[:8]

    new_transaction = {
        "id": new_id,
        "title": validated["title"],
        "type": validated["type"],
        "category": validated["category"],
        "amount": validated["amount"],
        "date": validated["date"],
        "notes": validated["notes"],
        "created_at": datetime.now().isoformat(),
    }

    transactions = load_transactions(filepath)
    transactions.append(new_transaction)
    save_transactions(transactions, filepath)

    return new_transaction


def get_all_transactions(filepath: str = DATA_FILE, sort_by_date: bool = True) -> list[dict]:
    """Retrieves all transactions, optionally sorted by date (newest first).

    Args:
        filepath: Storage file path.
        sort_by_date: Whether to sort descending by date.

    Returns:
        list[dict]: List of transactions.
    """
    transactions = load_transactions(filepath)
    if sort_by_date:
        # Sort descending: newest transactions appear first
        transactions.sort(key=lambda x: x.get("date", ""), reverse=True)
    return transactions


def get_transaction_by_id(tx_id: str, filepath: str = DATA_FILE) -> dict | None:
    """Finds a single transaction by its unique ID.

    Returns:
        dict: Transaction if found, else None.
    """
    transactions = load_transactions(filepath)
    for tx in transactions:
        if tx.get("id") == tx_id:
            return tx
    return None


def delete_transaction(tx_id: str, filepath: str = DATA_FILE) -> bool:
    """Removes a transaction by ID.

    Returns:
        bool: True if transaction was found and deleted, False otherwise.
    """
    transactions = load_transactions(filepath)
    initial_count = len(transactions)
    updated_transactions = [tx for tx in transactions if tx.get("id") != tx_id]

    if len(updated_transactions) == initial_count:
        return False  # ID not found

    save_transactions(updated_transactions, filepath)
    return True


def calculate_summary(filepath: str = DATA_FILE) -> dict:
    """Calculates overall financial summary metrics.

    Returns:
        dict: Summary containing total_income, total_expenses,
              balance, and transaction_count.
    """
    transactions = load_transactions(filepath)

    total_income = sum(
        tx["amount"] for tx in transactions if tx.get("type") == "income"
    )
    total_expenses = sum(
        tx["amount"] for tx in transactions if tx.get("type") == "expense"
    )
    balance = total_income - total_expenses

    return {
        "total_income": round(total_income, 2),
        "total_expenses": round(total_expenses, 2),
        "balance": round(balance, 2),
        "transaction_count": len(transactions),
    }
