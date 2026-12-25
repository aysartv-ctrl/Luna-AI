"""Official HTTP adapters for cloud and local model providers."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.providers.catalog import ResolvedProvider
from app.providers.errors import ProviderError, classify_exception, classify_status


def _headers_openai(api_key: str | None) -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


async def _raise_for_status(response: httpx.Response, provider: str) -> None:
    if response.status_code >= 400:
        body = (await response.aread()).decode("utf-8", errors="replace")[:400]
        error = classify_status(response.status_code, body)
        raise ProviderError(f"{provider}: {error}", error.kind, error.status_code)


async def stream_openai_compatible(
    resolved: ResolvedProvider,
    messages: list[dict[str, str]],
    timeout: float,
    default_base: str,
) -> AsyncIterator[str]:
    base = (resolved.base_url or default_base).rstrip("/")
    url = f"{base}/chat/completions"
    payload = {"model": resolved.model, "messages": messages, "stream": True}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, headers=_headers_openai(resolved.api_key), json=payload) as response:
                await _raise_for_status(response, resolved.provider)
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if not data or data == "[DONE]":
                        continue
                    try:
                        parsed = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    delta = parsed.get("choices", [{}])[0].get("delta", {})
                    text = delta.get("content")
                    if text:
                        yield text
    except ProviderError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise classify_exception(exc) from exc


async def stream_anthropic(
    resolved: ResolvedProvider,
    system_prompt: str,
    messages: list[dict[str, str]],
    timeout: float,
) -> AsyncIterator[str]:
    if not resolved.api_key:
        raise ProviderError("Anthropic API key is not configured", "auth")
    converted = [item for item in messages if item["role"] != "system"]
    payload = {
        "model": resolved.model,
        "max_tokens": 2048,
        "stream": True,
        "system": system_prompt,
        "messages": converted,
    }
    headers = {
        "x-api-key": resolved.api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream(
                "POST", "https://api.anthropic.com/v1/messages", headers=headers, json=payload
            ) as response:
                await _raise_for_status(response, "anthropic")
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if not data:
                        continue
                    try:
                        parsed = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    if parsed.get("type") == "content_block_delta":
                        text = parsed.get("delta", {}).get("text")
                        if text:
                            yield text
    except ProviderError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise classify_exception(exc) from exc


async def stream_gemini(
    resolved: ResolvedProvider,
    system_prompt: str,
    messages: list[dict[str, str]],
    timeout: float,
) -> AsyncIterator[str]:
    if not resolved.api_key:
        raise ProviderError("Google Gemini API key is not configured", "auth")
    contents: list[dict[str, Any]] = []
    for item in messages:
        if item["role"] == "system":
            continue
        role = "user" if item["role"] == "user" else "model"
        contents.append({"role": role, "parts": [{"text": item["content"]}]})
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{resolved.model}:streamGenerateContent?alt=sse&key={resolved.api_key}"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
    }
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, json=payload) as response:
                await _raise_for_status(response, "gemini")
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if not data:
                        continue
                    try:
                        parsed = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    candidates = parsed.get("candidates") or []
                    if not candidates:
                        continue
                    parts = candidates[0].get("content", {}).get("parts") or []
                    for part in parts:
                        text = part.get("text")
                        if text:
                            yield text
    except ProviderError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise classify_exception(exc) from exc


async def stream_ollama(
    resolved: ResolvedProvider,
    messages: list[dict[str, str]],
    timeout: float,
) -> AsyncIterator[str]:
    base = (resolved.base_url or "http://127.0.0.1:11434").rstrip("/")
    payload = {"model": resolved.model, "messages": messages, "stream": True}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", f"{base}/api/chat", json=payload) as response:
                await _raise_for_status(response, "ollama")
                async for line in response.aiter_lines():
                    if not line.strip():
                        continue
                    try:
                        parsed = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    text = (parsed.get("message") or {}).get("content")
                    if text:
                        yield text
    except ProviderError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise classify_exception(exc) from exc


async def stream_provider(
    resolved: ResolvedProvider,
    system_prompt: str,
    history: list[dict[str, str]],
    timeout: float,
) -> AsyncIterator[str]:
    messages = [{"role": "system", "content": system_prompt}, *history]
    if resolved.provider == "openai":
        if not resolved.api_key:
            raise ProviderError("OpenAI API key is not configured", "auth")
        async for token in stream_openai_compatible(resolved, messages, timeout, "https://api.openai.com/v1"):
            yield token
        return
    if resolved.provider == "groq":
        if not resolved.api_key:
            raise ProviderError("Groq API key is not configured", "auth")
        async for token in stream_openai_compatible(
            resolved, messages, timeout, "https://api.groq.com/openai/v1"
        ):
            yield token
        return
    if resolved.provider == "grok":
        if not resolved.api_key:
            raise ProviderError("xAI API key is not configured", "auth")
        async for token in stream_openai_compatible(resolved, messages, timeout, "https://api.x.ai/v1"):
            yield token
        return
    if resolved.provider == "openai_compatible":
        if not resolved.base_url:
            raise ProviderError("OpenAI-compatible base URL is not configured", "request")
        async for token in stream_openai_compatible(resolved, messages, timeout, resolved.base_url):
            yield token
        return
    if resolved.provider == "anthropic":
        async for token in stream_anthropic(resolved, system_prompt, history, timeout):
            yield token
        return
    if resolved.provider == "gemini":
        async for token in stream_gemini(resolved, system_prompt, history, timeout):
            yield token
        return
    if resolved.provider == "ollama":
        async for token in stream_ollama(resolved, messages, timeout):
            yield token
        return
    raise ProviderError(f"Unsupported provider: {resolved.provider}", "request")


async def complete_openai_compatible(
    resolved: ResolvedProvider,
    messages: list[dict[str, str]],
    timeout: float,
    default_base: str,
) -> str:
    base = (resolved.base_url or default_base).rstrip("/")
    url = f"{base}/chat/completions"
    payload = {"model": resolved.model, "messages": messages, "stream": False}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, headers=_headers_openai(resolved.api_key), json=payload)
            if response.status_code >= 400:
                error = classify_status(response.status_code, response.text[:400])
                raise ProviderError(f"{resolved.provider}: {error}", error.kind, error.status_code)
            data = response.json()
            return str(data.get("choices", [{}])[0].get("message", {}).get("content") or "")
    except ProviderError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise classify_exception(exc) from exc


async def complete_anthropic(
    resolved: ResolvedProvider,
    system_prompt: str,
    messages: list[dict[str, str]],
    timeout: float,
) -> str:
    if not resolved.api_key:
        raise ProviderError("Anthropic API key is not configured", "auth")
    converted = [item for item in messages if item["role"] != "system"]
    payload = {
        "model": resolved.model,
        "max_tokens": 2048,
        "stream": False,
        "system": system_prompt,
        "messages": converted,
    }
    headers = {
        "x-api-key": resolved.api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload)
            if response.status_code >= 400:
                error = classify_status(response.status_code, response.text[:400])
                raise ProviderError(f"anthropic: {error}", error.kind, error.status_code)
            data = response.json()
            parts = data.get("content") or []
            return "".join(str(part.get("text") or "") for part in parts if part.get("type") == "text")
    except ProviderError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise classify_exception(exc) from exc


async def complete_ollama(
    resolved: ResolvedProvider,
    messages: list[dict[str, str]],
    timeout: float,
) -> str:
    base = (resolved.base_url or "http://127.0.0.1:11434").rstrip("/")
    payload = {"model": resolved.model, "messages": messages, "stream": False}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(f"{base}/api/chat", json=payload)
            if response.status_code >= 400:
                error = classify_status(response.status_code, response.text[:400])
                raise ProviderError(f"ollama: {error}", error.kind, error.status_code)
            data = response.json()
            return str((data.get("message") or {}).get("content") or "")
    except ProviderError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise classify_exception(exc) from exc


async def complete_provider(
    resolved: ResolvedProvider,
    system_prompt: str,
    history: list[dict[str, str]],
    timeout: float,
) -> str:
    messages = [{"role": "system", "content": system_prompt}, *history]
    if resolved.provider == "openai":
        if not resolved.api_key:
            raise ProviderError("OpenAI API key is not configured", "auth")
        return await complete_openai_compatible(resolved, messages, timeout, "https://api.openai.com/v1")
    if resolved.provider == "groq":
        if not resolved.api_key:
            raise ProviderError("Groq API key is not configured", "auth")
        return await complete_openai_compatible(resolved, messages, timeout, "https://api.groq.com/openai/v1")
    if resolved.provider == "grok":
        if not resolved.api_key:
            raise ProviderError("xAI API key is not configured", "auth")
        return await complete_openai_compatible(resolved, messages, timeout, "https://api.x.ai/v1")
    if resolved.provider == "openai_compatible":
        if not resolved.base_url:
            raise ProviderError("OpenAI-compatible base URL is not configured", "request")
        return await complete_openai_compatible(resolved, messages, timeout, resolved.base_url)
    if resolved.provider == "anthropic":
        return await complete_anthropic(resolved, system_prompt, history, timeout)
    if resolved.provider == "ollama":
        return await complete_ollama(resolved, messages, timeout)
    raise ProviderError(f"Unsupported provider: {resolved.provider}", "request")
