from tests.conftest import collect_sse


def _create_chat(client, message: str) -> int:
    with client.stream("POST", "/api/chat/stream", json={"message": message}) as response:
        events = collect_sse(response)
    return next(payload["conversation_id"] for name, payload in events if name == "meta")


def test_rename_search_export_and_delete(client):
    conversation_id = _create_chat(client, "Inventory planning notes")
    renamed = client.patch(f"/api/conversations/{conversation_id}", json={"title": "Warehouse plan"})
    assert renamed.status_code == 200
    assert renamed.json()["title"] == "Warehouse plan"

    found = client.get("/api/conversations", params={"q": "Warehouse"}).json()
    assert any(item["id"] == conversation_id for item in found)

    markdown = client.get(f"/api/conversations/{conversation_id}/export", params={"format": "markdown"})
    assert markdown.status_code == 200
    assert "Warehouse plan" in markdown.text

    exported = client.get(f"/api/conversations/{conversation_id}/export", params={"format": "json"})
    assert exported.status_code == 200
    assert exported.json()["id"] == conversation_id

    deleted = client.delete(f"/api/conversations/{conversation_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/conversations/{conversation_id}").status_code == 404


def test_edit_user_message(client):
    conversation_id = _create_chat(client, "Original question")
    conversation = client.get(f"/api/conversations/{conversation_id}").json()
    message_id = conversation["messages"][0]["id"]
    edited = client.patch(
        f"/api/conversations/{conversation_id}/messages/{message_id}",
        json={"content": "Edited question"},
    )
    assert edited.status_code == 200
    assert edited.json()["content"] == "Edited question"


def test_search_treats_sql_metacharacters_as_text(client):
    _create_chat(client, "normal conversation")
    response = client.get("/api/conversations", params={"q": "'; DROP TABLE conversations; --"})
    assert response.status_code == 200
    remaining = client.get("/api/conversations")
    assert remaining.status_code == 200
    assert len(remaining.json()) >= 1
