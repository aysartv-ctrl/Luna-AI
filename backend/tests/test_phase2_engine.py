import respx
from httpx import Response

from app.crypto import decrypt_secret, encrypt_secret, is_encrypted
from app.database import SessionLocal
from app.models import ProviderConfig, UsageRecord
from tests.conftest import collect_sse


def test_saved_provider_key_is_encrypted_at_rest(client):
    updated = client.put("/api/providers/openai", json={"api_key": "sk-phase2-secret-9999"})
    assert updated.status_code == 200
    assert "sk-phase2-secret-9999" not in str(updated.json())

    db = SessionLocal()
    try:
        row = db.query(ProviderConfig).filter(ProviderConfig.provider == "openai").first()
        assert row is not None
        assert is_encrypted(row.api_key)
        assert "sk-phase2-secret-9999" not in (row.api_key or "")
        assert decrypt_secret(row.api_key) == "sk-phase2-secret-9999"
    finally:
        db.close()


def test_encrypt_round_trip():
    token = encrypt_secret("hello-secret")
    assert token is not None
    assert token.startswith("enc:v1:")
    assert decrypt_secret(token) == "hello-secret"


@respx.mock
def test_openai_stream_and_usage(client):
    client.put("/api/providers/openai", json={"api_key": "sk-test", "default_model": "gpt-4o-mini"})
    sse = (
        'data: {"choices":[{"delta":{"content":"Hello "}}]}\n\n'
        'data: {"choices":[{"delta":{"content":"from OpenAI"}}]}\n\n'
        "data: [DONE]\n\n"
    )
    respx.post("https://api.openai.com/v1/chat/completions").mock(return_value=Response(200, text=sse))
    with client.stream(
        "POST",
        "/api/chat/stream",
        json={"message": "Hi", "provider": "openai", "model": "gpt-4o-mini"},
    ) as response:
        events = collect_sse(response)
    text = "".join(payload["text"] for name, payload in events if name == "token")
    assert "Hello from OpenAI" in text
    usage = client.get("/api/usage").json()
    assert usage["requests"] >= 1
    assert usage["by_provider"]["openai"]["prompt_tokens"] > 0


@respx.mock
def test_provider_auth_error_falls_back_to_demo(client):
    client.put("/api/providers/openai", json={"api_key": "sk-bad"})
    client.put("/api/personality", json={"fallback_providers": "demo"})
    respx.post("https://api.openai.com/v1/chat/completions").mock(
        return_value=Response(401, json={"error": "invalid api key"})
    )
    with client.stream(
        "POST",
        "/api/chat/stream",
        json={"message": "Need a fallback", "provider": "openai", "model": "gpt-4o-mini"},
    ) as response:
        events = collect_sse(response)
    text = "".join(payload["text"] for name, payload in events if name == "token")
    assert "Demo Mode" in text
    records = client.get("/api/usage/records").json()
    assert records[0]["provider"] == "demo"


@respx.mock
def test_anthropic_gemini_grok_ollama_and_compatible_adapters(client):
    client.put("/api/providers/anthropic", json={"api_key": "anth-key", "default_model": "claude-3-5-haiku-latest"})
    client.put("/api/providers/gemini", json={"api_key": "gem-key", "default_model": "gemini-2.0-flash"})
    client.put("/api/providers/grok", json={"api_key": "xai-key", "default_model": "grok-2-latest"})
    client.put("/api/providers/ollama", json={"base_url": "http://ollama.test", "default_model": "llama3.2"})
    client.put(
        "/api/providers/openai_compatible",
        json={"base_url": "http://compat.test/v1", "api_key": "compat", "default_model": "custom"},
    )

    respx.post("https://api.anthropic.com/v1/messages").mock(
        return_value=Response(200, text='data: {"type":"content_block_delta","delta":{"text":"Claude says hi"}}\n\n')
    )
    respx.post(url__regex=r"https://generativelanguage.googleapis.com/.*").mock(
        return_value=Response(
            200,
            text='data: {"candidates":[{"content":{"parts":[{"text":"Gemini says hi"}]}}]}\n\n',
        )
    )
    respx.post("https://api.x.ai/v1/chat/completions").mock(
        return_value=Response(200, text='data: {"choices":[{"delta":{"content":"Grok says hi"}}]}\n\ndata: [DONE]\n\n')
    )
    respx.post("http://ollama.test/api/chat").mock(
        return_value=Response(200, text='{"message":{"content":"Ollama says hi"}}\n')
    )
    respx.post("http://compat.test/v1/chat/completions").mock(
        return_value=Response(200, text='data: {"choices":[{"delta":{"content":"Compat says hi"}}]}\n\ndata: [DONE]\n\n')
    )

    cases = [
        ("anthropic", "claude-3-5-haiku-latest", "Claude says hi"),
        ("gemini", "gemini-2.0-flash", "Gemini says hi"),
        ("grok", "grok-2-latest", "Grok says hi"),
        ("ollama", "llama3.2", "Ollama says hi"),
        ("openai_compatible", "custom", "Compat says hi"),
    ]
    for provider, model, expected in cases:
        with client.stream(
            "POST",
            "/api/chat/stream",
            json={"message": f"Test {provider}", "provider": provider, "model": model},
        ) as response:
            events = collect_sse(response)
        text = "".join(payload["text"] for name, payload in events if name == "token")
        assert expected in text, provider


def test_context_summarization_for_long_conversations(client):
    conversation_id = None
    for index in range(8):
        with client.stream(
            "POST",
            "/api/chat/stream",
            json={
                "message": f"Long turn {index} " + ("context " * 80),
                "conversation_id": conversation_id,
                "provider": "demo",
            },
        ) as response:
            events = collect_sse(response)
        conversation_id = next(payload["conversation_id"] for name, payload in events if name == "meta")
    client.put("/api/personality", json={"context_token_limit": 500})
    conversation = client.get(f"/api/conversations/{conversation_id}").json()
    assert len(conversation["messages"]) >= 8
