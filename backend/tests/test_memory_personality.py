def test_memory_crud_and_search(client):
    created = client.post("/api/memories", json={"content": "Prefers metric units", "tags": "prefs"})
    assert created.status_code == 200
    memory_id = created.json()["id"]

    listed = client.get("/api/memories").json()
    assert any(item["id"] == memory_id for item in listed)

    updated = client.patch(f"/api/memories/{memory_id}", json={"content": "Prefers imperial units"})
    assert updated.json()["content"] == "Prefers imperial units"

    found = client.get("/api/memories/search", params={"q": "imperial units"}).json()
    assert any(item["id"] == memory_id for item in found)

    deleted = client.delete(f"/api/memories/{memory_id}")
    assert deleted.status_code == 200
    assert client.get("/api/memories").json() == []


def test_personality_update(client):
    current = client.get("/api/personality").json()
    assert current["assistant_name"] == "Luna"
    updated = client.put(
        "/api/personality",
        json={
            "assistant_name": "Nova",
            "communication_style": "concise",
            "response_length": "short",
            "personality": "direct",
            "preferred_language": "English",
            "default_provider": "demo",
            "default_model": "luna-demo",
            "memory_enabled": True,
            "memory_max_inject": 4,
        },
    )
    assert updated.status_code == 200
    data = updated.json()
    assert data["assistant_name"] == "Nova"
    assert data["response_length"] == "short"
    assert data["memory_max_inject"] == 4
