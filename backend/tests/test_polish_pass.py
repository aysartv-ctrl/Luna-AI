from app.logging_setup import redact_text
from app.services.usage import estimate_cost


def test_pricing_catalog_uses_verified_models_and_rates(client):
    catalog = client.get("/api/providers/catalog").json()
    openai_ids = [item["model_id"] for item in catalog["providers"]["openai"]["models"]]
    assert "gpt-6.2-sol" in openai_ids
    assert "gpt-6-luna" in openai_ids
    assert catalog["fallback_chains"]["balanced_default"]["chain"][0]["model_id"] == "gpt-6.2-sol"
    providers = client.get("/api/providers").json()
    openai = next(item for item in providers if item["provider"] == "openai")
    assert "gpt-6.2-sol" in openai["models"]
    # gpt-6-luna is $0.10 / $0.50 per 1M tokens
    assert estimate_cost("gpt-6-luna", 1_000_000, 1_000_000) == 0.6
    assert estimate_cost("luna-demo", 1000, 1000) == 0.0


def test_inventory_rejects_negative_quantity_and_duplicate_sku(client):
    created = client.post(
        "/api/business/inventory",
        json={"name": "Shea Butter", "sku": "SB-250", "quantity": 24, "unit_cost": 6, "unit_price": 12, "reorder_level": 5},
    )
    assert created.status_code == 200
    negative = client.post(
        "/api/business/inventory",
        json={"name": "Bad", "sku": "NEG-1", "quantity": -1},
    )
    assert negative.status_code == 422
    duplicate = client.post(
        "/api/business/inventory",
        json={"name": "Copy", "sku": "SB-250", "quantity": 1},
    )
    assert duplicate.status_code == 409


def test_empty_memory_search_returns_no_false_matches(client):
    client.post("/api/memories", json={"content": "Shop opens at 9 AM"})
    found = client.get("/api/memories/search", params={"q": "quantum astrophysics"})
    assert found.status_code == 200
    assert found.json() == []
    arabic = client.post("/api/memories", json={"content": "المتجر يفتح الساعة ٩"})
    assert arabic.status_code == 200
    hits = client.get("/api/memories/search", params={"q": "المتجر"}).json()
    assert hits


def test_currency_peg_conversion_and_csv_bom(client):
    settings = client.get("/api/personality").json()
    assert settings["base_currency"] == "XCD"
    assert settings["usd_to_xcd_peg"] == 2.7
    client.post(
        "/api/business/sales",
        json={"item_name": "Online order", "quantity": 1, "unit_price": 100, "currency": "USD"},
    )
    pnl = client.get("/api/business/pnl").json()
    assert pnl["sales_total"] == 270.0
    assert pnl["currency"] == "XCD"
    csv_response = client.get("/api/business/export.csv")
    assert csv_response.text.startswith("\ufeff")
    assert "sale" in csv_response.text


def test_rate_limit_returns_429(client, monkeypatch):
    from app.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "rate_limit_per_minute", 3)
    statuses = [client.get("/api/memories").status_code for _ in range(5)]
    assert 429 in statuses
    monkeypatch.setattr(settings, "rate_limit_per_minute", 1000)


def test_log_redaction_masks_provider_keys():
    message = "Authorization: Bearer secret-token sk-test-1234567890abcdef"
    redacted = redact_text(message)
    assert "sk-test-1234567890abcdef" not in redacted
    assert "[REDACTED]" in redacted


def test_security_headers_present(client):
    response = client.get("/api/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
