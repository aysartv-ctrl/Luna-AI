"""Business summaries, profit and loss, invoices, and exports."""

from __future__ import annotations

import csv
import io

from fpdf import FPDF
from sqlalchemy.orm import Session

from app.models import Customer, Debt, InventoryItem, Invoice, Sale, Supplier, Transaction
from app.pillow_guard import apply_pillow_guards
from app.schemas import csv_safe


SUPPORTED_CURRENCIES = {"USD", "XCD"}


def normalize_currency(value: str | None) -> str:
    currency = (value or "USD").upper()
    return currency if currency in SUPPORTED_CURRENCIES else "XCD"


def financial_summary(db: Session) -> dict[str, float | int]:
    from app.services.currency import currency_settings, to_base

    settings = currency_settings(db)
    transactions = db.query(Transaction).all()
    income = sum(to_base(item.amount, item.currency, settings) for item in transactions if item.kind == "income")
    expenses = sum(to_base(item.amount, item.currency, settings) for item in transactions if item.kind == "expense")
    debts = db.query(Debt).filter(Debt.status != "paid").all()
    owed_by_me = sum(item.amount for item in debts if item.direction == "owed_by_me")
    owed_to_me = sum(item.amount for item in debts if item.direction == "owed_to_me")
    customers = db.query(Customer).all()
    receivables = sum(to_base(item.balance, item.currency, settings) for item in customers if item.balance > 0)
    inventory = db.query(InventoryItem).all()
    inventory_value = sum(max(item.quantity, 0) * item.unit_cost for item in inventory)
    low_stock = sum(1 for item in inventory if item.quantity <= item.reorder_level)
    sales_total = sum(to_base(item.total, item.currency, settings) for item in db.query(Sale).all())
    return {
        "income": round(income, 2),
        "expenses": round(expenses, 2),
        "net": round(income - expenses, 2),
        "open_debts_owed_by_me": round(owed_by_me, 2),
        "open_debts_owed_to_me": round(owed_to_me, 2),
        "customer_receivables": round(receivables, 2),
        "inventory_value": round(inventory_value, 2),
        "low_stock_count": low_stock,
        "sales_total": round(sales_total, 2),
    }


def profit_and_loss(db: Session) -> dict[str, float]:
    from app.services.currency import currency_settings, to_base

    settings = currency_settings(db)
    summary = financial_summary(db)
    sales_total = float(summary.get("sales_total", 0) or 0)
    income = float(summary["income"]) + sales_total
    expenses = float(summary["expenses"])
    inventory = {item.name.lower(): item for item in db.query(InventoryItem).all()}
    cogs = 0.0
    for sale in db.query(Sale).all():
        match = inventory.get(sale.item_name.lower())
        if match:
            cogs += sale.quantity * match.unit_cost
    payables = sum(to_base(item.balance, item.currency, settings) for item in db.query(Supplier).all() if item.balance > 0)
    gross_profit = income - cogs
    return {
        "income": round(income, 2),
        "sales_total": round(sales_total, 2),
        "cogs": round(cogs, 2),
        "expenses": round(expenses, 2),
        "gross_profit": round(gross_profit, 2),
        "net_profit": round(gross_profit - expenses, 2),
        "receivables": float(summary["customer_receivables"]),
        "payables": round(payables, 2),
        "base_currency": settings["base_currency"],
        "usd_to_xcd_peg": settings["usd_to_xcd_peg"],
    }


def invoice_total(invoice: Invoice) -> float:
    return round(sum(line.quantity * line.unit_price for line in invoice.lines), 2)


def export_csv(rows: list[dict], fieldnames: list[str]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow({key: csv_safe(row.get(key, "")) for key in fieldnames})
    return "\ufeff" + buffer.getvalue()


def invoice_pdf(invoice: Invoice) -> bytes:
    apply_pillow_guards()
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, f"Invoice {invoice.number}", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 8, f"Customer: {invoice.customer_name or 'Walk-in'}", new_x="LMARGIN", new_y="NEXT")
    symbol = "EC$" if invoice.currency == "XCD" else "US$"
    pdf.cell(0, 8, f"Currency: {invoice.currency} ({symbol})", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Status: {invoice.status}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    for line in invoice.lines:
        amount = line.quantity * line.unit_price
        pdf.cell(0, 8, f"{line.description}  x{line.quantity}  {symbol} {amount:.2f}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, f"Total: {symbol} {invoice_total(invoice):.2f}", new_x="LMARGIN", new_y="NEXT")
    if invoice.notes:
        pdf.set_font("Helvetica", size=11)
        pdf.multi_cell(0, 6, invoice.notes)
    return bytes(pdf.output())


def summary_pdf(db: Session, currency: str) -> bytes:
    apply_pillow_guards()
    pnl = profit_and_loss(db)
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Luna AI profit and loss", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=12)
    for key, value in pnl.items():
        if isinstance(value, (int, float)):
            pdf.cell(0, 8, f"{key.replace('_', ' ').title()}: {value:.2f} {currency}", new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.cell(0, 8, f"{key.replace('_', ' ').title()}: {value}", new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
