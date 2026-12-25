"""Receivables aging, split-tender payments, and invoice reconciliation."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload

from app.models import CreditNote, Customer, Invoice, Payment, PaymentAllocation, PaymentTender
from app.services.business import invoice_total, normalize_currency
from app.services.currency import money


TENDER_METHODS = {"cash", "card", "bank_transfer", "store_credit"}
OPEN_STATUSES = {"issued", "partial", "overdue", "sent"}
BUCKETS = ("Current", "1-30", "31-60", "61-90", "90+")


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def invoice_balance(invoice: Invoice) -> Decimal:
    total = money(invoice_total(invoice))
    paid = money(getattr(invoice, "amount_paid", 0) or 0)
    remaining = total - paid
    return remaining if remaining > 0 else money(0)


def refresh_invoice_status(invoice: Invoice, today: date | None = None) -> None:
    today = today or date.today()
    if invoice.status in {"void", "credited", "draft"}:
        return
    remaining = invoice_balance(invoice)
    total = money(invoice_total(invoice))
    due = _parse_date(invoice.due_date) or _parse_date(invoice.issued_on) or (
        invoice.created_at.date() if invoice.created_at else today
    )
    if remaining <= 0 and total > 0:
        invoice.status = "paid"
    elif money(invoice.amount_paid or 0) > 0:
        invoice.status = "overdue" if due < today else "partial"
    elif due < today:
        invoice.status = "overdue"
    elif invoice.status == "draft":
        invoice.status = "draft"
    else:
        invoice.status = "issued"


def receivables_aging(db: Session, as_of: str | None = None) -> dict:
    today = _parse_date(as_of) or date.today()
    buckets = {name: money(0) for name in BUCKETS}
    invoices_out = []
    unapplied = money(0)
    invoices = db.query(Invoice).options(joinedload(Invoice.lines)).all()
    for invoice in invoices:
        if invoice.status in {"draft", "void", "credited"}:
            continue
        refresh_invoice_status(invoice, today)
        remaining = invoice_balance(invoice)
        if remaining <= 0:
            continue
        due = _parse_date(invoice.due_date) or _parse_date(invoice.issued_on) or (
            invoice.created_at.date() if invoice.created_at else today
        )
        days = (today - due).days
        if days <= 0:
            bucket = "Current"
        elif days <= 30:
            bucket = "1-30"
        elif days <= 60:
            bucket = "31-60"
        elif days <= 90:
            bucket = "61-90"
        else:
            bucket = "90+"
        buckets[bucket] += remaining
        invoices_out.append(
            {
                "id": invoice.id,
                "number": invoice.number,
                "customer_name": invoice.customer_name,
                "status": invoice.status,
                "due_date": due.isoformat(),
                "days_overdue": max(days, 0),
                "balance": float(remaining),
                "bucket": bucket,
                "currency": invoice.currency,
            }
        )
    for customer in db.query(Customer).all():
        credit = money(getattr(customer, "store_credit", 0) or 0)
        if credit > 0:
            unapplied += credit
    payments = db.query(Payment).filter(Payment.status == "posted").all()
    for payment in payments:
        leftover = money(payment.unapplied_amount or 0)
        if leftover > 0:
            unapplied += leftover
    db.commit()
    total = sum(buckets.values(), money(0))
    return {
        "as_of": today.isoformat(),
        "buckets": {name: float(buckets[name]) for name in BUCKETS},
        "total_receivables": float(total),
        "unapplied_credits": float(unapplied),
        "net_receivables": float(total - unapplied),
        "invoices": invoices_out,
    }


def _customer(db: Session, customer_id: int | None) -> Customer | None:
    if not customer_id:
        return None
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


def apply_payment(
    db: Session,
    *,
    customer_id: int | None,
    invoice_id: int | None,
    tenders: list[dict],
    matching: str = "explicit",
    currency: str = "XCD",
    notes: str = "",
) -> dict:
    if matching not in {"explicit", "fifo"}:
        raise HTTPException(status_code=400, detail="matching must be explicit or fifo")
    if not tenders:
        raise HTTPException(status_code=400, detail="At least one tender is required")

    currency = normalize_currency(currency)
    customer = _customer(db, customer_id)
    tender_total = money(0)
    cash_total = money(0)
    store_credit_used = money(0)
    cleaned: list[tuple[str, Decimal, str]] = []
    for tender in tenders:
        method = str(tender.get("method") or "").strip()
        if method not in TENDER_METHODS:
            raise HTTPException(status_code=400, detail=f"Unsupported tender method: {method}")
        amount = money(tender.get("amount") or 0)
        if amount <= 0:
            raise HTTPException(status_code=400, detail="Tender amounts must be greater than zero")
        tender_currency = normalize_currency(tender.get("currency") or currency)
        if method == "store_credit":
            store_credit_used += amount
        if method == "cash":
            cash_total += amount
        tender_total += amount
        cleaned.append((method, amount, tender_currency))

    if store_credit_used > 0:
        if customer is None:
            raise HTTPException(status_code=400, detail="Store credit requires a customer")
        available = money(customer.store_credit or 0)
        if store_credit_used > available:
            raise HTTPException(status_code=400, detail="Insufficient store credit")

    target_invoices: list[Invoice] = []
    if matching == "explicit":
        if not invoice_id:
            raise HTTPException(status_code=400, detail="Explicit matching requires invoice_id")
        invoice = db.get(Invoice, invoice_id)
        if invoice is None:
            raise HTTPException(status_code=404, detail="Invoice not found")
        if invoice.status in {"void", "credited", "draft"}:
            raise HTTPException(status_code=400, detail="Invoice cannot accept payments in its current status")
        target_invoices = [invoice]
        if customer is None and invoice.customer_id:
            customer = _customer(db, invoice.customer_id)
    else:
        query = db.query(Invoice).options(joinedload(Invoice.lines)).filter(Invoice.status.notin_(["draft", "void", "credited", "paid"]))
        if customer_id:
            query = query.filter(Invoice.customer_id == customer_id)
        target_invoices = query.order_by(Invoice.id.asc()).all()

    remaining_tender = tender_total
    allocations: list[tuple[Invoice, Decimal]] = []
    amount_due = money(0)
    for invoice in target_invoices:
        due = invoice_balance(invoice)
        amount_due += due
        if remaining_tender <= 0 or due <= 0:
            continue
        applied = due if remaining_tender >= due else remaining_tender
        allocations.append((invoice, applied))
        remaining_tender -= applied

    change = money(0)
    overpay = remaining_tender
    if overpay > 0:
        if matching == "explicit" and cash_total > 0 and overpay <= cash_total:
            change = overpay
            overpay = money(0)
        elif matching == "explicit" and overpay > cash_total:
            # Non-cash overpayment cannot be returned as cash change.
            change = cash_total
            overpay = overpay - cash_total
        if overpay > 0 and customer is None:
            raise HTTPException(status_code=400, detail="Overpayment requires a customer so it can become store credit")

    payment = Payment(
        customer_id=customer.id if customer else customer_id,
        invoice_id=invoice_id,
        currency=currency,
        amount=float(tender_total),
        change_given=float(change),
        unapplied_amount=float(overpay),
        matching=matching,
        notes=notes,
    )
    db.add(payment)
    db.flush()
    for method, amount, tender_currency in cleaned:
        db.add(PaymentTender(payment_id=payment.id, method=method, amount=float(amount), currency=tender_currency))
    for invoice, applied in allocations:
        db.add(PaymentAllocation(payment_id=payment.id, invoice_id=invoice.id, amount=float(applied)))
        invoice.amount_paid = float(money(invoice.amount_paid or 0) + applied)
        refresh_invoice_status(invoice)
        if invoice.customer_id:
            owner = db.get(Customer, invoice.customer_id)
            if owner is not None:
                owner.balance = float(max(money(owner.balance or 0) - applied, money(0)))
    if store_credit_used > 0 and customer is not None:
        customer.store_credit = float(money(customer.store_credit or 0) - store_credit_used)
    if overpay > 0 and customer is not None:
        customer.store_credit = float(money(customer.store_credit or 0) + overpay)
    db.commit()
    db.refresh(payment)
    return serialize_payment(payment)


def serialize_payment(payment: Payment) -> dict:
    return {
        "id": payment.id,
        "customer_id": payment.customer_id,
        "invoice_id": payment.invoice_id,
        "amount": payment.amount,
        "change_given": payment.change_given,
        "unapplied_amount": payment.unapplied_amount,
        "matching": payment.matching,
        "status": payment.status,
        "currency": payment.currency,
        "tenders": [{"method": item.method, "amount": item.amount, "currency": item.currency} for item in payment.tenders],
        "allocations": [{"invoice_id": item.invoice_id, "amount": item.amount} for item in payment.allocations],
    }


def void_invoice(db: Session, invoice_id: int, reason: str = "") -> dict:
    invoice = db.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if invoice.status == "void":
        return {"id": invoice.id, "status": invoice.status}
    paid = money(invoice.amount_paid or 0)
    invoice.status = "void"
    if paid > 0 and invoice.customer_id:
        customer = db.get(Customer, invoice.customer_id)
        if customer is not None:
            customer.store_credit = float(money(customer.store_credit or 0) + paid)
            customer.balance = float(money(customer.balance or 0) + paid)
    invoice.notes = (invoice.notes + f"\nVoided: {reason}").strip()
    db.commit()
    return {"id": invoice.id, "status": invoice.status, "number": invoice.number}


def issue_invoice(db: Session, invoice_id: int, due_date: str | None = None) -> dict:
    invoice = db.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if invoice.status not in {"draft", "issued"}:
        raise HTTPException(status_code=400, detail="Only draft invoices can be issued")
    invoice.status = "issued"
    invoice.issued_on = invoice.issued_on or date.today().isoformat()
    invoice.due_date = due_date or invoice.due_date or invoice.issued_on
    if invoice.customer_id:
        customer = db.get(Customer, invoice.customer_id)
        if customer is not None:
            customer.balance = float(money(customer.balance or 0) + invoice_balance(invoice))
    db.commit()
    return {"id": invoice.id, "status": invoice.status, "due_date": invoice.due_date}


def create_credit_note(db: Session, invoice_id: int, amount: float | None = None, reason: str = "") -> dict:
    invoice = db.query(Invoice).options(joinedload(Invoice.lines)).filter(Invoice.id == invoice_id).first()
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if invoice.status in {"void", "draft"}:
        raise HTTPException(status_code=400, detail="Cannot credit a draft or void invoice")
    credit_amount = money(amount if amount is not None else invoice_balance(invoice) or invoice_total(invoice))
    if credit_amount <= 0:
        raise HTTPException(status_code=400, detail="Credit amount must be greater than zero")
    count = db.query(CreditNote).count() + 1
    note = CreditNote(invoice_id=invoice.id, number=f"CN-{count:04d}", amount=float(credit_amount), reason=reason)
    db.add(note)
    invoice.amount_paid = float(money(invoice.amount_paid or 0) + credit_amount)
    if invoice_balance(invoice) <= 0:
        invoice.status = "credited"
    else:
        refresh_invoice_status(invoice)
    if invoice.customer_id:
        customer = db.get(Customer, invoice.customer_id)
        if customer is not None:
            leftover = credit_amount - invoice_balance(invoice)
            customer.balance = float(max(money(customer.balance or 0) - credit_amount, money(0)))
            if leftover > 0:
                customer.store_credit = float(money(customer.store_credit or 0) + leftover)
    db.commit()
    db.refresh(note)
    return {"id": note.id, "number": note.number, "amount": note.amount, "invoice_status": invoice.status}


def reverse_payment(db: Session, payment_id: int) -> dict:
    payment = (
        db.query(Payment)
        .options(joinedload(Payment.allocations), joinedload(Payment.tenders))
        .filter(Payment.id == payment_id)
        .first()
    )
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    if payment.status == "reversed":
        return serialize_payment(payment)
    for allocation in payment.allocations:
        invoice = db.get(Invoice, allocation.invoice_id)
        if invoice is None:
            continue
        invoice.amount_paid = float(max(money(invoice.amount_paid or 0) - money(allocation.amount), money(0)))
        if invoice.status not in {"void", "credited"}:
            invoice.status = "issued"
            refresh_invoice_status(invoice)
        if invoice.customer_id:
            customer = db.get(Customer, invoice.customer_id)
            if customer is not None:
                customer.balance = float(money(customer.balance or 0) + money(allocation.amount))
    if payment.unapplied_amount and payment.customer_id:
        customer = db.get(Customer, payment.customer_id)
        if customer is not None:
            customer.store_credit = float(max(money(customer.store_credit or 0) - money(payment.unapplied_amount), money(0)))
    for tender in payment.tenders:
        if tender.method == "store_credit" and payment.customer_id:
            customer = db.get(Customer, payment.customer_id)
            if customer is not None:
                customer.store_credit = float(money(customer.store_credit or 0) + money(tender.amount))
    payment.status = "reversed"
    db.commit()
    db.refresh(payment)
    return serialize_payment(payment)
