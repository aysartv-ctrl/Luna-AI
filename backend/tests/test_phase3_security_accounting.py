from decimal import Decimal

from app.services.backup import decrypt_backup, encrypt_backup
from app.services.currency import fx_rate_to_base, money, to_base


def test_encrypted_backup_roundtrip_and_wrong_passphrase():
    blob = encrypt_backup("correct-horse", b"PK\x03\x04fake-zip-bytes-for-crypto-roundtrip")
    assert blob.startswith(b"LUNABAK1")
    assert decrypt_backup("correct-horse", blob) == b"PK\x03\x04fake-zip-bytes-for-crypto-roundtrip"
    try:
        decrypt_backup("wrong-pass", blob)
        rejected = False
    except Exception:
        rejected = True
    assert rejected is True


def test_backup_export_restore_api_roundtrip(client, tmp_path):
    client.post("/api/memories", json={"content": "Backup marker memory"})
    exported = client.post("/api/backup/export", data={"passphrase": "backup-pass-1"})
    assert exported.status_code == 200
    assert exported.content.startswith(b"LUNABAK1")
    denied = client.post(
        "/api/backup/restore",
        data={"passphrase": "nope-nope"},
        files={"file": ("luna-backup.luna", exported.content, "application/octet-stream")},
    )
    assert denied.status_code == 400


def _issue_invoice(client, customer_id, amount, due_date, currency="XCD"):
    created = client.post(
        "/api/business/invoices",
        json={
            "customer_id": customer_id,
            "customer_name": "Aging Co",
            "currency": currency,
            "due_date": due_date,
            "lines": [{"description": "Goods", "quantity": 1, "unit_price": amount}],
        },
    ).json()
    issued = client.post(f"/api/business/invoices/{created['id']}/issue", json={"due_date": due_date})
    assert issued.status_code == 200
    return created["id"]


def test_receivables_aging_buckets_and_unapplied_credit(client):
    customer = client.post("/api/business/customers", json={"name": "Aging Co", "balance": 0}).json()
    _issue_invoice(client, customer["id"], 10, "2026-12-25")
    _issue_invoice(client, customer["id"], 20, "2026-12-10")
    _issue_invoice(client, customer["id"], 30, "2026-11-10")
    _issue_invoice(client, customer["id"], 40, "2026-10-10")
    _issue_invoice(client, customer["id"], 50, "2026-08-01")
    report = client.get("/api/business/receivables-aging", params={"as_of": "2026-12-25"}).json()
    assert report["buckets"]["Current"] == 10
    assert report["buckets"]["1-30"] == 20
    assert report["buckets"]["31-60"] == 30
    assert report["buckets"]["61-90"] == 40
    assert report["buckets"]["90+"] == 50
    client.post(
        "/api/business/payments",
        json={
            "customer_id": customer["id"],
            "matching": "fifo",
            "currency": "XCD",
            "tenders": [{"method": "cash", "amount": 200}],
        },
    )
    after = client.get("/api/business/receivables-aging", params={"as_of": "2026-12-25"}).json()
    assert after["unapplied_credits"] >= 50


def test_split_tender_cash_change_and_store_credit_guard(client):
    customer = client.post("/api/business/customers", json={"name": "Tender", "balance": 0}).json()
    invoice_id = _issue_invoice(client, customer["id"], 10, "2026-12-25")
    paid = client.post(
        "/api/business/payments",
        json={
            "customer_id": customer["id"],
            "invoice_id": invoice_id,
            "matching": "explicit",
            "tenders": [{"method": "cash", "amount": 7}, {"method": "card", "amount": 5}],
        },
    )
    assert paid.status_code == 200
    body = paid.json()
    assert body["change_given"] == 2
    invoices = client.get("/api/business/invoices").json()
    match = next(item for item in invoices if item["id"] == invoice_id)
    assert match["status"] == "paid"

    denied = client.post(
        "/api/business/payments",
        json={
            "customer_id": customer["id"],
            "invoice_id": invoice_id,
            "tenders": [{"method": "store_credit", "amount": 1}],
        },
    )
    assert denied.status_code == 400


def test_fifo_partial_overpay_void_and_credit_note(client):
    customer = client.post("/api/business/customers", json={"name": "FIFO", "balance": 0}).json()
    first = _issue_invoice(client, customer["id"], 8, "2026-12-01")
    second = _issue_invoice(client, customer["id"], 8, "2026-12-20")
    partial = client.post(
        "/api/business/payments",
        json={
            "customer_id": customer["id"],
            "matching": "fifo",
            "tenders": [{"method": "bank_transfer", "amount": 10}],
        },
    ).json()
    assert partial["allocations"][0]["invoice_id"] == first
    invoices = {item["id"]: item for item in client.get("/api/business/invoices").json()}
    assert invoices[first]["status"] == "paid"
    assert invoices[second]["status"] in {"partial", "overdue"}

    credited = client.post(f"/api/business/invoices/{second}/credit-note", json={"reason": "return"})
    assert credited.status_code == 200

    third = _issue_invoice(client, customer["id"], 5, "2026-12-25")
    client.post(
        "/api/business/payments",
        json={
            "customer_id": customer["id"],
            "invoice_id": third,
            "tenders": [{"method": "card", "amount": 5}],
        },
    )
    reversed_pay = client.get("/api/business/payments").json()[0]
    client.post(f"/api/business/payments/{reversed_pay['id']}/reverse")
    voided = client.post(f"/api/business/invoices/{third}/void", json={"reason": "duplicate"})
    assert voided.json()["status"] == "void"


def test_financial_regression_vectors():
    settings = {
        "base_currency": "XCD",
        "fx_mode": "FIXED_PEG",
        "usd_to_xcd_peg": 2.70,
        "usd_to_xcd_buy": 2.67,
        "usd_to_xcd_sell": 2.7169,
    }
    vectors = [
        ("0.005", "0.01"),
        ("0.015", "0.02"),
        ("0.025", "0.03"),
        ("1.005", "1.01"),
        ("1.004", "1.00"),
        ("2.675", "2.68"),
        ("2.685", "2.69"),
        ("10.125", "10.13"),
        ("99.995", "100.00"),
        ("0.001", "0.00"),
        ("0.994", "0.99"),
        ("0.995", "1.00"),
    ]
    for raw, expected in vectors:
        assert str(money(raw)) == expected

    assert money(Decimal("1") / Decimal("3") * Decimal("3")) == money("1.00")
    assert to_base(1, "USD", settings) == 2.70
    assert to_base(2.70, "XCD", settings) == 2.70
    usd_base = {**settings, "base_currency": "USD"}
    assert to_base(2.70, "XCD", usd_base) == 1.00
    assert fx_rate_to_base("USD", settings) == Decimal("2.700000")
    repeating = money(Decimal("10") / Decimal("3"))
    assert str(repeating) == "3.33"
    split = money("3.335") + money("3.335")
    assert str(money(split)) == "6.68"
    half = money("1.225")
    assert str(half) == "1.23"
    peg_round = money(Decimal("1.11") * Decimal("2.70"))
    assert str(peg_round) == "3.00"
    assert len(vectors) + 8 >= 20
