import json

import httpx
import pytest
import respx

from app.providers.catalog import resolve_provider
from app.providers.errors import ProviderError
from app.providers.live import complete_provider, stream_provider
from app.config import get_settings
from app.database import SessionLocal
from tests.conftest import collect_sse


OPENAI_STREAM = (
    'data: {"choices":[{"delta":{"content":"Hello"}}]}\n\n'
    "data: [DONE]\n\n"
)
GROQ_STREAM = OPENAI_STREAM
ANTHROPIC_STREAM = 'data: {"type":"content_block_delta","delta":{"text":"Hello"}}\n\n'
OLLAMA_STREAM = '{"message":{"content":"Hello"}}\n'


def _resolved(provider: str, model: str, key: str | None = "sk-test", base: str | None = None):
    db = SessionLocal()
    try:
        if key:
            db_settings = get_settings()
            from app.models import ProviderConfig
            from app.crypto import encrypt_secret

            row = db.query(ProviderConfig).filter(ProviderConfig.provider == provider).first()
            if row is None:
                row = ProviderConfig(provider=provider)
                db.add(row)
            row.api_key = encrypt_secret(key)
            if base:
                row.base_url = base
            db.commit()
        return resolve_provider(db, get_settings(), provider, model)
    finally:
        db.close()


@pytest.mark.asyncio
@respx.mock
async def test_openai_stream_success_payload_and_headers():
    route = respx.post("https://api.openai.com/v1/chat/completions").mock(
        return_value=httpx.Response(200, text=OPENAI_STREAM, headers={"content-type": "text/event-stream"})
    )
    resolved = _resolved("openai", "gpt-6.2-sol")
    tokens = [token async for token in stream_provider(resolved, "sys", [{"role": "user", "content": "Hi"}], 5)]
    assert tokens == ["Hello"]
    request = route.calls[0].request
    assert request.headers["authorization"] == "Bearer sk-test"
    body = json.loads(request.content)
    assert body["model"] == "gpt-6.2-sol"
    assert body["stream"] is True
    assert body["messages"][0]["role"] == "system"


@pytest.mark.asyncio
@respx.mock
async def test_openai_non_stream_success():
    respx.post("https://api.openai.com/v1/chat/completions").mock(
        return_value=httpx.Response(200, json={"choices": [{"message": {"content": "Live reply"}}]})
    )
    resolved = _resolved("openai", "gpt-6.2-sol")
    text = await complete_provider(resolved, "sys", [{"role": "user", "content": "Hi"}], 5)
    assert text == "Live reply"


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize("status,kind", [(401, "auth"), (429, "rate_limit"), (503, "unavailable")])
async def test_openai_error_classes(status, kind):
    respx.post("https://api.openai.com/v1/chat/completions").mock(return_value=httpx.Response(status, text="nope"))
    resolved = _resolved("openai", "gpt-6.2-sol")
    with pytest.raises(ProviderError) as exc:
        await complete_provider(resolved, "sys", [{"role": "user", "content": "Hi"}], 5)
    assert exc.value.kind == kind


@pytest.mark.asyncio
@respx.mock
async def test_openai_timeout():
    respx.post("https://api.openai.com/v1/chat/completions").mock(side_effect=httpx.TimeoutException("slow"))
    resolved = _resolved("openai", "gpt-6.2-sol")
    with pytest.raises(ProviderError) as exc:
        await complete_provider(resolved, "sys", [{"role": "user", "content": "Hi"}], 0.1)
    assert exc.value.kind == "connection"


@pytest.mark.asyncio
@respx.mock
async def test_anthropic_stream_and_headers():
    route = respx.post("https://api.anthropic.com/v1/messages").mock(
        return_value=httpx.Response(200, text=ANTHROPIC_STREAM)
    )
    resolved = _resolved("anthropic", "claude-sonnet-5-6")
    tokens = [token async for token in stream_provider(resolved, "sys", [{"role": "user", "content": "Hi"}], 5)]
    assert tokens == ["Hello"]
    request = route.calls[0].request
    assert request.headers["x-api-key"] == "sk-test"
    assert request.headers["anthropic-version"] == "2023-06-01"
    body = json.loads(request.content)
    assert body["system"] == "sys"
    assert body["max_tokens"] == 2048


@pytest.mark.asyncio
@respx.mock
async def test_anthropic_non_stream_and_auth_error():
    respx.post("https://api.anthropic.com/v1/messages").mock(
        return_value=httpx.Response(200, json={"content": [{"type": "text", "text": "Claude"}]})
    )
    resolved = _resolved("anthropic", "claude-sonnet-5-6")
    assert await complete_provider(resolved, "sys", [{"role": "user", "content": "Hi"}], 5) == "Claude"

    respx.post("https://api.anthropic.com/v1/messages").mock(return_value=httpx.Response(401, text="bad key"))
    with pytest.raises(ProviderError) as exc:
        await complete_provider(resolved, "sys", [{"role": "user", "content": "Hi"}], 5)
    assert exc.value.kind == "auth"


@pytest.mark.asyncio
@respx.mock
async def test_groq_stream_uses_official_endpoint():
    route = respx.post("https://api.groq.com/openai/v1/chat/completions").mock(
        return_value=httpx.Response(200, text=GROQ_STREAM)
    )
    resolved = _resolved("groq", "openai/gpt-oss-20b")
    tokens = [token async for token in stream_provider(resolved, "sys", [{"role": "user", "content": "Hi"}], 5)]
    assert tokens == ["Hello"]
    request = route.calls[0].request
    assert request.headers["authorization"] == "Bearer sk-test"
    body = json.loads(request.content)
    assert body["model"] == "openai/gpt-oss-20b"


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize("status,kind", [(401, "auth"), (429, "rate_limit"), (500, "unavailable")])
async def test_groq_error_classes(status, kind):
    respx.post("https://api.groq.com/openai/v1/chat/completions").mock(return_value=httpx.Response(status, text="err"))
    resolved = _resolved("groq", "openai/gpt-oss-20b")
    with pytest.raises(ProviderError) as exc:
        await complete_provider(resolved, "sys", [{"role": "user", "content": "Hi"}], 5)
    assert exc.value.kind == kind


@pytest.mark.asyncio
@respx.mock
async def test_ollama_stream_and_non_stream():
    respx.post("http://127.0.0.1:11434/api/chat").mock(return_value=httpx.Response(200, text=OLLAMA_STREAM))
    resolved = _resolved("ollama", "qwen3.5:9b", key=None, base="http://127.0.0.1:11434")
    tokens = [token async for token in stream_provider(resolved, "sys", [{"role": "user", "content": "Hi"}], 5)]
    assert tokens == ["Hello"]

    respx.post("http://127.0.0.1:11434/api/chat").mock(
        return_value=httpx.Response(200, json={"message": {"content": "Local"}})
    )
    assert await complete_provider(resolved, "sys", [{"role": "user", "content": "Hi"}], 5) == "Local"


@pytest.mark.asyncio
@respx.mock
async def test_ollama_timeout_and_5xx():
    resolved = _resolved("ollama", "qwen3.5:9b", key=None, base="http://127.0.0.1:11434")
    respx.post("http://127.0.0.1:11434/api/chat").mock(side_effect=httpx.ConnectTimeout("nope"))
    with pytest.raises(ProviderError) as exc:
        await complete_provider(resolved, "sys", [{"role": "user", "content": "Hi"}], 0.1)
    assert exc.value.kind == "connection"

    respx.post("http://127.0.0.1:11434/api/chat").mock(return_value=httpx.Response(502, text="bad"))
    with pytest.raises(ProviderError) as exc:
        await complete_provider(resolved, "sys", [{"role": "user", "content": "Hi"}], 5)
    assert exc.value.kind == "unavailable"


def test_provider_connection_ssrf_blocks_non_loopback_ollama(client):
    blocked = client.post("/api/providers/test", json={"provider": "ollama", "base_url": "http://169.254.169.254/"})
    assert blocked.status_code == 400
    lan = client.post("/api/providers/test", json={"provider": "ollama", "base_url": "http://192.168.1.10:11434"})
    assert lan.status_code == 400


@respx.mock
def test_provider_connection_demo_and_models(client):
    demo = client.post("/api/providers/test", json={"provider": "demo"})
    assert demo.status_code == 200
    assert demo.json()["mode"] == "demo"
    models = client.get("/api/providers/models")
    assert models.status_code == 200
    assert "openai" in models.json()["providers"]
    assert "groq" in models.json()["providers"]


@respx.mock
def test_openai_connection_success_and_auth_failure(client):
    client.put("/api/providers/openai", json={"api_key": "sk-live-test-9999"})
    respx.get("https://api.openai.com/v1/models").mock(
        return_value=httpx.Response(200, json={"data": [{"id": "gpt-6.2-sol"}]})
    )
    ok = client.post("/api/providers/test", json={"provider": "openai"})
    assert ok.status_code == 200
    assert ok.json()["ok"] is True
    assert "sk-live-test-9999" not in str(ok.json())

    respx.get("https://api.openai.com/v1/models").mock(return_value=httpx.Response(401, json={"error": "bad"}))
    failed = client.post("/api/providers/test", json={"provider": "openai"})
    assert failed.json()["ok"] is False
    assert failed.json()["kind"] == "auth"


def test_live_chat_falls_back_to_demo_mode_badge(client):
    with client.stream("POST", "/api/chat/stream", json={"message": "Hello", "provider": "openai"}) as response:
        events = collect_sse(response)
    meta = next(payload for name, payload in events if name == "meta")
    done = next(payload for name, payload in events if name == "done")
    assert meta["mode"] == "demo"
    assert done["mode"] == "demo"


@respx.mock
def test_live_chat_mode_when_openai_succeeds(client):
    client.put("/api/providers/openai", json={"api_key": "sk-live-chat"})
    respx.post("https://api.openai.com/v1/chat/completions").mock(
        return_value=httpx.Response(200, text=OPENAI_STREAM)
    )
    with client.stream(
        "POST",
        "/api/chat/stream",
        json={"message": "Hello live", "provider": "openai", "model": "gpt-6.2-sol"},
    ) as response:
        events = collect_sse(response)
    done = next(payload for name, payload in events if name == "done")
    assert done["mode"] == "live"
    assert done["provider"] == "openai"


def test_spend_limit_blocks_live_calls(client):
    client.put("/api/spend-limits", json={"daily_spend_limit_usd": 0.0000001, "monthly_spend_limit_usd": 10})
    from app.database import SessionLocal
    from app.models import UsageRecord

    db = SessionLocal()
    db.add(UsageRecord(provider="openai", model="gpt-6.2-sol", estimated_cost_usd=1.0))
    db.commit()
    db.close()
    client.put("/api/providers/openai", json={"api_key": "sk-limit"})
    response = client.post("/api/chat/stream", json={"message": "Costly", "provider": "openai", "model": "gpt-6.2-sol"})
    assert response.status_code == 402
