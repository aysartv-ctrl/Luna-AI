def test_business_records_summary_and_csv(client):
    income = client.post(
        "/api/business/transactions",
        json={"kind": "income", "amount": 200, "category": "sales", "description": "Invoice 1"},
    )
    expense = client.post(
        "/api/business/transactions",
        json={"kind": "expense", "amount": 50, "category": "supplies", "description": "Paper"},
    )
    assert income.status_code == 200
    assert expense.status_code == 200

    client.post("/api/business/debts", json={"name": "Supplier", "amount": 30, "direction": "owed_by_me"})
    client.post("/api/business/customers", json={"name": "Ada", "balance": 40})
    client.post(
        "/api/business/inventory",
        json={"name": "Notebook", "sku": "NB-1", "quantity": 2, "unit_cost": 3, "unit_price": 6, "reorder_level": 5},
    )
    client.post("/api/business/tasks", json={"title": "Send invoices"})
    client.post("/api/business/notes", json={"title": "Hours", "content": "Open 9-5"})

    summary = client.get("/api/business/summary").json()
    assert summary["income"] == 200
    assert summary["expenses"] == 50
    assert summary["net"] == 150
    assert summary["low_stock_count"] == 1

    csv_response = client.get("/api/business/export.csv")
    assert csv_response.status_code == 200
    assert "sales" in csv_response.text
    assert "Ada" in csv_response.text


def test_productivity_tools(client):
    todo = client.post("/api/productivity/todos", json={"title": "Call supplier"})
    assert todo.status_code == 200
    todo_id = todo.json()["id"]
    updated = client.patch(
        f"/api/productivity/todos/{todo_id}",
        json={"title": "Call supplier", "done": True, "priority": "high"},
    )
    assert updated.json()["done"] is True

    project = client.post("/api/productivity/projects", json={"name": "Launch", "description": "Q1"})
    assert project.status_code == 200

    note = client.post("/api/productivity/notes", json={"title": "Ideas", "content": "Try a weekly review", "tags": "work"})
    assert note.status_code == 200
    found = client.get("/api/productivity/notes", params={"q": "weekly"}).json()
    assert found

    plan = client.post(
        "/api/productivity/plans",
        json={"plan_date": "2026-12-25", "focus": "Ship Luna", "items": ["tests", "docs"], "notes": ""},
    )
    assert plan.status_code == 200
    assert plan.json()["items"] == ["tests", "docs"]

    reminder = client.post(
        "/api/productivity/reminders",
        json={"title": "Standup", "remind_at": "2026-12-26T09:00:00"},
    )
    assert reminder.status_code == 200

    knowledge = client.post(
        "/api/productivity/knowledge",
        json={"title": "Refund policy", "content": "Refunds within 14 days", "tags": "policy"},
    )
    assert knowledge.status_code == 200
    hits = client.get("/api/productivity/knowledge", params={"q": "Refund"}).json()
    assert hits
