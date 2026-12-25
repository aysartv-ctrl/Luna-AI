"""Business summaries and CSV export helpers."""

from __future__ import annotations

import csv
import io

from sqlalchemy.orm import Session

from app.models import Customer, Debt, InventoryItem, Transaction
from app.schemas import csv_safe


def financial_summary(db: Session) -> dict[str, float | int]:
    transactions = db.query(Transaction).all()
    income = sum(item.amount for item in transactions if item.kind == "income")
    expenses = sum(item.amount for item in transactions if item.kind == "expense")
    debts = db.query(Debt).filter(Debt.status != "paid").all()
    owed_by_me = sum(item.amount for item in debts if item.direction == "owed_by_me")
    owed_to_me = sum(item.amount for item in debts if item.direction == "owed_to_me")
    customers = db.query(Customer).all()
    receivables = sum(item.balance for item in customers if item.balance > 0)
    inventory = db.query(InventoryItem).all()
    inventory_value = sum(item.quantity * item.unit_cost for item in inventory)
    low_stock = sum(1 for item in inventory if item.quantity <= item.reorder_level)
    return {
        "income": round(income, 2),
        "expenses": round(expenses, 2),
        "net": round(income - expenses, 2),
        "open_debts_owed_by_me": round(owed_by_me, 2),
        "open_debts_owed_to_me": round(owed_to_me, 2),
        "customer_receivables": round(receivables, 2),
        "inventory_value": round(inventory_value, 2),
        "low_stock_count": low_stock,
    }


def export_csv(rows: list[dict], fieldnames: list[str]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow({key: csv_safe(row.get(key, "")) for key in fieldnames})
    return buffer.getvalue()
