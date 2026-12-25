"""Verified Dec 2026 model catalog, rates, and fallback chains."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path


PRICING_PATH = Path(__file__).resolve().parent / "data" / "provider-pricing.json"

PROVIDER_KEY_MAP = {
    "openai": "openai",
    "anthropic": "anthropic",
    "google_gemini": "gemini",
    "xai_grok": "grok",
    "ollama": "ollama",
    "groq": "groq",
}


@lru_cache
def load_pricing() -> dict:
    return json.loads(PRICING_PATH.read_text(encoding="utf-8"))


def catalog_models(provider: str) -> list[str]:
    data = load_pricing()
    for source_key, mapped in PROVIDER_KEY_MAP.items():
        if mapped == provider:
            return [item["model_id"] for item in data["providers"][source_key]["models"]]
    return []


def model_record(model_id: str) -> dict | None:
    data = load_pricing()
    for provider in data["providers"].values():
        for item in provider["models"]:
            if item["model_id"] == model_id:
                return item
    return None


def rates_per_1m(model_id: str) -> tuple[float, float]:
    record = model_record(model_id)
    if record is None:
        if model_id == "luna-demo":
            return (0.0, 0.0)
        return (0.5, 1.5)
    return (float(record["input_per_1m_usd"]), float(record["output_per_1m_usd"]))


def context_window(model_id: str) -> int | None:
    record = model_record(model_id)
    if not record:
        return None
    return record.get("context_window_tokens")


def fallback_chains() -> dict:
    return load_pricing()["fallback_chains"]


def default_model_for(provider: str) -> str | None:
    models = catalog_models(provider)
    if provider == "openai":
        return "gpt-6.2-sol"
    if provider == "anthropic":
        return "claude-sonnet-5-6"
    if provider == "gemini":
        return "gemini-helium"
    if provider == "grok":
        return "grok-4.5"
    if provider == "ollama":
        return "qwen3.5:9b"
    if provider == "groq":
        return "openai/gpt-oss-20b"
    return models[0] if models else None


def catalog_payload() -> dict:
    data = load_pricing()
    providers = {}
    for source_key, mapped in PROVIDER_KEY_MAP.items():
        source = data["providers"][source_key]
        providers[mapped] = {
            "display_name": source["display_name"],
            "pricing_url": source["pricing_url"],
            "verified_date": source["verified_date"],
            "models": source["models"],
        }
    return {
        "verified_date": data["verified_date"],
        "unit": data["unit"],
        "currency": data["currency"],
        "providers": providers,
        "fallback_chains": data["fallback_chains"],
    }
