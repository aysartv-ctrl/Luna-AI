from app.config import get_settings
from app.main import app


def test_agent_queue_progress_and_logs(client):
    created = client.post(
        "/api/agents/tasks",
        json={
            "agent_type": "research",
            "title": "Market scan",
            "instructions": "Summarize local inventory risks",
        },
    )
    assert created.status_code == 200
    task_id = created.json()["id"]
    assert created.json()["status"] == "queued"

    ran = client.post(f"/api/agents/tasks/{task_id}/run")
    assert ran.status_code == 200
    assert ran.json()["status"] == "completed"
    assert ran.json()["progress"] == 100
    assert "local tools" in ran.json()["result"].lower() or "research report" in ran.json()["result"].lower()

    logs = client.get(f"/api/agents/tasks/{task_id}/logs").json()
    assert logs


def test_destructive_agent_action_requires_approval(client):
    created = client.post(
        "/api/agents/tasks",
        json={
            "agent_type": "task_execution",
            "title": "Delete records",
            "instructions": "Delete all customer records",
            "destructive": True,
        },
    )
    assert created.status_code == 200
    task = created.json()
    assert task["status"] == "awaiting_approval"
    assert task["requires_approval"] is True

    blocked = client.post(f"/api/agents/tasks/{task['id']}/run")
    assert blocked.json()["status"] == "awaiting_approval"

    approved = client.post(f"/api/agents/tasks/{task['id']}/approve", json={"approved": True, "note": "reviewed"})
    assert approved.json()["status"] == "queued"

    ran = client.post(f"/api/agents/tasks/{task['id']}/run")
    assert ran.json()["status"] == "completed"
    assert "No destructive action was performed" in ran.json()["result"]


def test_permissions_can_be_updated(client):
    updated = client.patch(
        "/api/agents/permissions/coding",
        json={"can_write": True, "can_network": False},
    )
    assert updated.status_code == 200
    assert updated.json()["can_write"] is True
    assert updated.json()["can_network"] is False


def test_optional_auth_protects_api(client, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "luna_api_key", "test-secret-key")

    denied = client.get("/api/memories")
    assert denied.status_code == 401

    allowed = client.get("/api/memories", headers={"Authorization": "Bearer test-secret-key"})
    assert allowed.status_code == 200

    health = client.get("/api/health")
    assert health.status_code == 200

    # Restore default for later tests in the same process.
    monkeypatch.setattr(settings, "luna_api_key", None)
    app.dependency_overrides.clear()


def test_xss_payload_is_stored_as_text_not_executed(client):
    payload = "<script>alert('xss')</script>"
    created = client.post("/api/memories", json={"content": payload})
    assert created.status_code == 200
    stored = client.get("/api/memories").json()[0]["content"]
    assert stored == payload
