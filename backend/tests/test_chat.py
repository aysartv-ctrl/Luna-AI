from tests.conftest import collect_sse


def test_demo_chat_streams_and_persists(client):
    with client.stream(
        "POST",
        "/api/chat/stream",
        json={"message": "Hello Luna", "provider": "demo", "model": "luna-demo"},
    ) as response:
        assert response.status_code == 200
        events = collect_sse(response)

    names = [name for name, _ in events]
    assert "meta" in names
    assert "token" in names
    assert "done" in names
    meta = next(payload for name, payload in events if name == "meta")
    assert meta["demo"] is True
    text = "".join(payload["text"] for name, payload in events if name == "token")
    assert "Demo Mode" in text
    assert "not output from a real AI model" in text

    conversation_id = meta["conversation_id"]
    conversation = client.get(f"/api/conversations/{conversation_id}").json()
    assert len(conversation["messages"]) == 2
    assert conversation["messages"][0]["role"] == "user"
    assert conversation["messages"][1]["is_demo"] is True


def test_demo_chat_can_save_memory_and_todo(client):
    with client.stream("POST", "/api/chat/stream", json={"message": "/remember shop opens at 9"}) as response:
        events = collect_sse(response)
    text = "".join(payload["text"] for name, payload in events if name == "token")
    assert "Saved a local memory" in text
    memories = client.get("/api/memories").json()
    assert any("shop opens at 9" in item["content"] for item in memories)

    with client.stream("POST", "/api/chat/stream", json={"message": "/todo buy receipt paper"}) as response:
        collect_sse(response)
    todos = client.get("/api/productivity/todos").json()
    assert any(item["title"] == "buy receipt paper" for item in todos)


def test_regenerate_replaces_last_assistant_message(client):
    with client.stream("POST", "/api/chat/stream", json={"message": "First turn"}) as response:
        events = collect_sse(response)
    conversation_id = next(payload["conversation_id"] for name, payload in events if name == "meta")

    with client.stream(
        "POST",
        "/api/chat/stream",
        json={"message": "First turn", "conversation_id": conversation_id, "regenerate": True},
    ) as response:
        collect_sse(response)

    conversation = client.get(f"/api/conversations/{conversation_id}").json()
    roles = [message["role"] for message in conversation["messages"]]
    assert roles == ["user", "assistant"]


def test_unconfigured_provider_falls_back_to_demo(client):
    with client.stream(
        "POST",
        "/api/chat/stream",
        json={"message": "Use OpenAI please", "provider": "openai", "model": "gpt-4o-mini"},
    ) as response:
        events = collect_sse(response)
    meta = next(payload for name, payload in events if name == "meta")
    assert meta["provider"] == "demo"
    assert meta["demo"] is True
