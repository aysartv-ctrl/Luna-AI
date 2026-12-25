# Luna AI

Luna AI is an open-source, local-first assistant for chat, memory, business management, productivity, and controlled multi-agent work. It runs on ordinary computers with 16 GB RAM and an older CPU. Cloud AI does not need a dedicated GPU.

![Chat workspace in Demo Mode](docs/screenshots/chat.png)

## Public beta

Phase 3 is a public beta. Desktop installers are produced by GitHub Actions and are unsigned. Download links appear on the repository Releases page after a `v*` tag or a release workflow run.

- [Install guide](docs/INSTALL.md)
- [User manual](docs/USER_MANUAL.md)
- [FAQ](docs/FAQ.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Security](SECURITY.md)
- [Performance notes](PERFORMANCE.md)

Installer binaries are verified only after the native GitHub Actions workflow compiles them.

## Features

- Streaming chat with Markdown, code copy, folders, search, edit, regenerate, and export
- Official provider adapters for OpenAI, Anthropic, Groq, Gemini, xAI Grok, Ollama, and OpenAI-compatible endpoints
- Connection tests, masked local API keys, spend limits, and Demo vs Live labels
- Provider fallback, context summarization, and estimated token/cost tracking
- Clearly labeled Demo Mode with no paid API keys
- Long-term memory with semantic search, duplicate detection, retention, and JSON import/export
- Persistent agents with pause/resume/cancel, approval gates, and crash recovery
- Business dashboard with customers, suppliers, sales, invoices, aging, split tender, P&L, CSV/PDF export, and USD/XCD
- Encrypted API keys, encrypted backups, optional session auth, rate limiting, and upload validation
- Browser, Docker, and Tauri desktop packaging for Windows, macOS, and Linux

## Quick start

See [docs/QUICKSTART.md](docs/QUICKSTART.md).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
cd frontend && npm install && npm run build && cd ..
cd backend && uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`.

## Screenshots

![Business dashboard](docs/screenshots/business.png)
![Agent dashboard](docs/screenshots/agents.png)
![Usage dashboard](docs/screenshots/usage.png)

## Documentation

- [Quick start](docs/QUICKSTART.md)
- [Install](docs/INSTALL.md)
- [User manual](docs/USER_MANUAL.md)
- [FAQ](docs/FAQ.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Architecture](docs/ARCHITECTURE.md)
- [API overview](docs/API.md)
- [Desktop packaging](desktop/README.md)
- [Security](SECURITY.md)
- [Development status](DEVELOPMENT_STATUS.md)
- [Roadmap](ROADMAP.md)

## Tests

```bash
cd backend && pytest -q
cd ../frontend && npm run typecheck && npm test && npm run build
```

Browser tests, after the app is running:

```bash
cd frontend && npx playwright install chromium && npm run test:e2e
```

## License

MIT. See [LICENSE](LICENSE).
