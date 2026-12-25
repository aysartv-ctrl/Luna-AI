# Architecture

Luna AI is a local-first assistant. The FastAPI backend owns persistence, provider calls, agents, and security. The React frontend is a workspace UI that talks only to `/api`.

## Runtime

```text
Browser or Tauri shell
        |
        v
FastAPI  /api  + static frontend
        |
        +-- SQLite (data/luna.db)
        +-- encrypted provider keys
        +-- uploads (data/uploads)
        +-- optional cloud/local model APIs
```

## Backend modules

- `app/providers` — OpenAI, Anthropic, Gemini, Grok, Ollama, OpenAI-compatible, and Demo Mode
- `app/services/chat.py` — streaming, fallback, context windows, usage recording
- `app/pricing.py` — verified Dec 2026 model catalog, per-1M rates, and fallback chains
- `app/services/currency.py` — XCD/USD conversion with a configurable 2.70 peg
- `app/services/memory.py` — short-term conversation context and TF-IDF semantic search
- `app/services/agents.py` — multi-step local tool pipelines, approval gates, recovery
- `app/crypto.py` — Fernet encryption for stored API keys
- `app/auth.py` — optional sessions plus bootstrap API key

## Data

Business, memory, chat, and usage data stay in the local SQLite database. That database, uploads, and the encryption key file are gitignored.

## Desktop

The Tauri shell opens `http://127.0.0.1:8000`. Native installers are built on Windows, macOS, and Linux runners. See `desktop/README.md`.
