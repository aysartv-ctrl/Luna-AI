from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.auth import require_auth
from app.database import get_db
from app.models import BusinessNote, BusinessTask, Customer, Debt, InventoryItem, Invoice, InvoiceLine, Sale, Supplier, Transaction
from app.services.context import get_personality
from app.schemas import (
    BusinessNoteIn,
    BusinessNoteOut,
    BusinessTaskIn,
    BusinessTaskOut,
    CustomerIn,
    CustomerOut,
    DebtIn,
    DebtOut,
    FinancialSummary,
    InventoryIn,
    InventoryOut,
    TransactionIn,
    TransactionOut,
)
from app.services.accounting import (
    apply_payment,
    create_credit_note,
    issue_invoice,
    receivables_aging,
    reverse_payment,
    serialize_payment,
    void_invoice,
)
from app.services.business import (
    export_csv,
    financial_summary,
    invoice_pdf,
    invoice_total,
    normalize_currency,
    profit_and_loss,
    summary_pdf,
)
from app.models import Payment


router = APIRouter(prefix="/api/business", tags=["business"], dependencies=[Depends(require_auth)])


def _get_or_404(db: Session, model, item_id: int):
    item = db.get(model, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return item


@router.get("/summary", response_model=FinancialSummary)
def summary(db: Session = Depends(get_db)) -> dict:
    return financial_summary(db)


@router.get("/transactions", response_model=list[TransactionOut])
def list_transactions(db: Session = Depends(get_db)) -> list[Transaction]:
    return db.query(Transaction).order_by(Transaction.id.desc()).all()


@router.post("/transactions", response_model=TransactionOut)
def create_transaction(payload: TransactionIn, db: Session = Depends(get_db)) -> Transaction:
    item = Transaction(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/transactions/{item_id}")
def delete_transaction(item_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    db.delete(_get_or_404(db, Transaction, item_id))
    db.commit()
    return {"ok": True}


@router.get("/debts", response_model=list[DebtOut])
def list_debts(db: Session = Depends(get_db)) -> list[Debt]:
    return db.query(Debt).order_by(Debt.id.desc()).all()


@router.post("/debts", response_model=DebtOut)
def create_debt(payload: DebtIn, db: Session = Depends(get_db)) -> Debt:
    item = Debt(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/debts/{item_id}", response_model=DebtOut)
def update_debt(item_id: int, payload: DebtIn, db: Session = Depends(get_db)) -> Debt:
    item = _get_or_404(db, Debt, item_id)
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/debts/{item_id}")
def delete_debt(item_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    db.delete(_get_or_404(db, Debt, item_id))
    db.commit()
    return {"ok": True}


@router.get("/customers", response_model=list[CustomerOut])
def list_customers(db: Session = Depends(get_db)) -> list[Customer]:
    return db.query(Customer).order_by(Customer.id.desc()).all()


@router.post("/customers", response_model=CustomerOut)
def create_customer(payload: CustomerIn, db: Session = Depends(get_db)) -> Customer:
    item = Customer(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/customers/{item_id}", response_model=CustomerOut)
def update_customer(item_id: int, payload: CustomerIn, db: Session = Depends(get_db)) -> Customer:
    item = _get_or_404(db, Customer, item_id)
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/customers/{item_id}")
def delete_customer(item_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    db.delete(_get_or_404(db, Customer, item_id))
    db.commit()
    return {"ok": True}


@router.get("/inventory", response_model=list[InventoryOut])
def list_inventory(db: Session = Depends(get_db)) -> list[InventoryItem]:
    return db.query(InventoryItem).order_by(InventoryItem.id.desc()).all()


def _reject_duplicate_sku(db: Session, sku: str, item_id: int | None = None) -> None:
    cleaned = sku.strip()
    if not cleaned:
        return
    query = db.query(InventoryItem).filter(InventoryItem.sku == cleaned)
    if item_id is not None:
        query = query.filter(InventoryItem.id != item_id)
    if query.first() is not None:
        raise HTTPException(status_code=409, detail=f"SKU '{cleaned}' already exists")


@router.post("/inventory", response_model=InventoryOut)
def create_inventory(payload: InventoryIn, db: Session = Depends(get_db)) -> InventoryItem:
    _reject_duplicate_sku(db, payload.sku)
    item = InventoryItem(**payload.model_dump())
    item.sku = payload.sku.strip()
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/inventory/{item_id}", response_model=InventoryOut)
def update_inventory(item_id: int, payload: InventoryIn, db: Session = Depends(get_db)) -> InventoryItem:
    item = _get_or_404(db, InventoryItem, item_id)
    _reject_duplicate_sku(db, payload.sku, item_id)
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    item.sku = payload.sku.strip()
    db.commit()
    db.refresh(item)
    return item


@router.delete("/inventory/{item_id}")
def delete_inventory(item_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    db.delete(_get_or_404(db, InventoryItem, item_id))
    db.commit()
    return {"ok": True}


@router.get("/tasks", response_model=list[BusinessTaskOut])
def list_tasks(db: Session = Depends(get_db)) -> list[BusinessTask]:
    return db.query(BusinessTask).order_by(BusinessTask.id.desc()).all()


@router.post("/tasks", response_model=BusinessTaskOut)
def create_task(payload: BusinessTaskIn, db: Session = Depends(get_db)) -> BusinessTask:
    item = BusinessTask(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/tasks/{item_id}", response_model=BusinessTaskOut)
def update_task(item_id: int, payload: BusinessTaskIn, db: Session = Depends(get_db)) -> BusinessTask:
    item = _get_or_404(db, BusinessTask, item_id)
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/tasks/{item_id}")
def delete_task(item_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    db.delete(_get_or_404(db, BusinessTask, item_id))
    db.commit()
    return {"ok": True}


@router.get("/notes", response_model=list[BusinessNoteOut])
def list_notes(db: Session = Depends(get_db)) -> list[BusinessNote]:
    return db.query(BusinessNote).order_by(BusinessNote.id.desc()).all()


@router.post("/notes", response_model=BusinessNoteOut)
def create_note(payload: BusinessNoteIn, db: Session = Depends(get_db)) -> BusinessNote:
    item = BusinessNote(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/notes/{item_id}", response_model=BusinessNoteOut)
def update_note(item_id: int, payload: BusinessNoteIn, db: Session = Depends(get_db)) -> BusinessNote:
    item = _get_or_404(db, BusinessNote, item_id)
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/notes/{item_id}")
def delete_note(item_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    db.delete(_get_or_404(db, BusinessNote, item_id))
    db.commit()
    return {"ok": True}


@router.get("/export.csv")
def export_business_csv(db: Session = Depends(get_db)) -> Response:
    rows = []
    for item in db.query(Transaction).all():
        rows.append(
            {
                "type": item.kind,
                "name": item.category,
                "amount": item.amount,
                "status": "",
                "details": item.description,
            }
        )
    for item in db.query(Debt).all():
        rows.append(
            {
                "type": f"debt:{item.direction}",
                "name": item.name,
                "amount": item.amount,
                "status": item.status,
                "details": item.notes,
            }
        )
    for item in db.query(Customer).all():
        rows.append(
            {
                "type": "customer",
                "name": item.name,
                "amount": item.balance,
                "status": "",
                "details": item.notes,
            }
        )
    for item in db.query(Sale).all():
        rows.append(
            {
                "type": "sale",
                "name": item.item_name,
                "amount": f"{item.total:.2f}",
                "status": item.currency,
                "details": f"qty={item.quantity};price={item.unit_price}",
            }
        )
    for item in db.query(Supplier).all():
        rows.append(
            {
                "type": "supplier",
                "name": item.name,
                "amount": f"{item.balance:.2f}",
                "status": item.currency,
                "details": item.notes,
            }
        )
    for item in db.query(InventoryItem).all():
        rows.append(
            {
                "type": "inventory",
                "name": item.name,
                "amount": item.quantity,
                "status": item.sku,
                "details": f"cost={item.unit_cost};price={item.unit_price}",
            }
        )
    body = export_csv(rows, ["type", "name", "amount", "status", "details"])
    return Response(
        content=body,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="luna-business.csv"'},
    )


@router.get("/pnl")
def pnl(db: Session = Depends(get_db)) -> dict:
    personality = get_personality(db)
    data = profit_and_loss(db)
    data["currency"] = data.get("base_currency") or normalize_currency(personality.base_currency or personality.currency)
    return data


@router.get("/export.pdf")
def export_pdf(db: Session = Depends(get_db)) -> Response:
    personality = get_personality(db)
    body = summary_pdf(db, normalize_currency(personality.currency))
    return Response(
        content=body,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="luna-pnl.pdf"'},
    )


@router.get("/suppliers")
def list_suppliers(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {
            "id": item.id,
            "name": item.name,
            "email": item.email,
            "phone": item.phone,
            "balance": item.balance,
            "notes": item.notes,
            "currency": item.currency,
        }
        for item in db.query(Supplier).order_by(Supplier.id.desc()).all()
    ]


@router.post("/suppliers")
def create_supplier(payload: dict, db: Session = Depends(get_db)) -> dict:
    item = Supplier(
        name=str(payload.get("name") or "").strip(),
        email=str(payload.get("email") or ""),
        phone=str(payload.get("phone") or ""),
        balance=float(payload.get("balance") or 0),
        notes=str(payload.get("notes") or ""),
        currency=normalize_currency(payload.get("currency")),
    )
    if not item.name:
        raise HTTPException(status_code=400, detail="Supplier name is required")
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "name": item.name, "balance": item.balance, "currency": item.currency}


@router.get("/sales")
def list_sales(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {
            "id": item.id,
            "item_name": item.item_name,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "total": item.total,
            "currency": item.currency,
            "customer_id": item.customer_id,
        }
        for item in db.query(Sale).order_by(Sale.id.desc()).all()
    ]


@router.post("/sales")
def create_sale(payload: dict, db: Session = Depends(get_db)) -> dict:
    quantity = float(payload.get("quantity") or 1)
    unit_price = float(payload.get("unit_price") or 0)
    item = Sale(
        customer_id=payload.get("customer_id"),
        item_name=str(payload.get("item_name") or "").strip(),
        quantity=quantity,
        unit_price=unit_price,
        total=round(quantity * unit_price, 2),
        currency=normalize_currency(payload.get("currency")),
        sold_on=str(payload.get("sold_on") or ""),
    )
    if not item.item_name:
        raise HTTPException(status_code=400, detail="Sale item name is required")
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "item_name": item.item_name, "total": item.total, "currency": item.currency}


@router.get("/invoices")
def list_invoices(db: Session = Depends(get_db)) -> list[dict]:
    invoices = db.query(Invoice).order_by(Invoice.id.desc()).all()
    return [
        {
            "id": item.id,
            "number": item.number,
            "customer_name": item.customer_name,
            "status": item.status,
            "currency": item.currency,
            "total": invoice_total(item),
        }
        for item in invoices
    ]


@router.post("/invoices")
def create_invoice(payload: dict, db: Session = Depends(get_db)) -> dict:
    lines = payload.get("lines") or []
    if not isinstance(lines, list) or not lines:
        raise HTTPException(status_code=400, detail="Invoice lines are required")
    count = db.query(Invoice).count() + 1
    invoice = Invoice(
        number=str(payload.get("number") or f"INV-{count:04d}"),
        customer_id=payload.get("customer_id"),
        customer_name=str(payload.get("customer_name") or ""),
        status=str(payload.get("status") or "draft"),
        currency=normalize_currency(payload.get("currency")),
        notes=str(payload.get("notes") or ""),
        due_date=str(payload.get("due_date") or "") or None,
        issued_on=str(payload.get("issued_on") or "") or None,
    )
    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    for line in lines:
        db.add(
            InvoiceLine(
                invoice_id=invoice.id,
                description=str(line.get("description") or "Item"),
                quantity=float(line.get("quantity") or 1),
                unit_price=float(line.get("unit_price") or 0),
            )
        )
    db.commit()
    db.refresh(invoice)
    return {"id": invoice.id, "number": invoice.number, "total": invoice_total(invoice), "currency": invoice.currency}


@router.get("/invoices/{invoice_id}/pdf")
def invoice_pdf_export(invoice_id: int, db: Session = Depends(get_db)) -> Response:
    invoice = db.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return Response(
        content=invoice_pdf(invoice),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{invoice.number}.pdf"'},
    )


@router.get("/receivables-aging")
def aging(as_of: str | None = None, db: Session = Depends(get_db)) -> dict:
    return receivables_aging(db, as_of)


@router.post("/invoices/{invoice_id}/issue")
def issue(invoice_id: int, payload: dict | None = None, db: Session = Depends(get_db)) -> dict:
    payload = payload or {}
    return issue_invoice(db, invoice_id, payload.get("due_date"))


@router.post("/invoices/{invoice_id}/void")
def void(invoice_id: int, payload: dict | None = None, db: Session = Depends(get_db)) -> dict:
    payload = payload or {}
    return void_invoice(db, invoice_id, str(payload.get("reason") or ""))


@router.post("/invoices/{invoice_id}/credit-note")
def credit_note(invoice_id: int, payload: dict | None = None, db: Session = Depends(get_db)) -> dict:
    payload = payload or {}
    amount = payload.get("amount")
    return create_credit_note(db, invoice_id, float(amount) if amount is not None else None, str(payload.get("reason") or ""))


@router.post("/payments")
def create_payment(payload: dict, db: Session = Depends(get_db)) -> dict:
    return apply_payment(
        db,
        customer_id=payload.get("customer_id"),
        invoice_id=payload.get("invoice_id"),
        tenders=payload.get("tenders") or [],
        matching=str(payload.get("matching") or "explicit"),
        currency=str(payload.get("currency") or "XCD"),
        notes=str(payload.get("notes") or ""),
    )


@router.get("/payments")
def list_payments(db: Session = Depends(get_db)) -> list[dict]:
    return [serialize_payment(item) for item in db.query(Payment).order_by(Payment.id.desc()).all()]


@router.post("/payments/{payment_id}/reverse")
def reverse(payment_id: int, db: Session = Depends(get_db)) -> dict:
    return reverse_payment(db, payment_id)
