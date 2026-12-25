# Luna AI

Luna AI is an open-source, local-first assistant for chat, memory, personality, business tracking, productivity, and a controlled multi-agent queue. It runs on ordinary consumer computers and does not require a local GPU. Cloud inference uses official provider APIs with keys you supply. Demo Mode works with no paid keys.

## Features

- Streaming AI chat (SSE) with Markdown, syntax-highlighted code blocks, and copy buttons
- Conversation history, search, rename, delete, message editing, regeneration, and Markdown/JSON export
- Safe file attachments with type, size, filename, and magic-byte checks
- Official integrations for OpenAI, Anthropic, Google Gemini, xAI Grok, Ollama, and OpenAI-compatible endpoints
- Clearly labeled Demo Mode that exercises chat, storage, memory, personality, business tools, productivity tools, and the agent queue
- Persistent SQLite memory with retrieval, editing, and user control
- Personality settings: name, style, length, instructions, language, default provider and model
- Business tools: income, expenses, debts, customers, inventory, tasks, notes, summaries, CSV export
- Productivity tools: todos, projects, notes, daily plans, in-app reminders, searchable knowledge
- Controlled agents with a shared queue, logs, permissions, and human-approval gates
- Optional bearer-token authentication for remote deployments

## Stack

- Backend: Python, FastAPI, SQLite, SQLAlchemy, Pydantic, Pytest
- Frontend: React, TypeScript, Tailwind CSS, Vite
- Packaging: Docker, docker-compose, GitHub Actions

## Quick start

### 1. Backend

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend (development)

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. The Vite dev server proxies `/api` to the backend.

### 3. Combined production-style run

```bash
cd frontend && npm install && npm run build && cd ..
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. FastAPI serves the built UI and the API.

### Docker

```bash
cp .env.example .env
docker compose up --build
```

## Demo Mode

If no real provider key is configured, Luna stays in Demo Mode. Demo replies always include a banner stating that the text is simulated locally and is not output from a real AI model.

Useful demo commands:

- `/help`
- `/remember shop opens at 9`
- `/todo buy receipt paper`
- `/income 120 weekend sales`
- `/expense 18 supplies`
- `/summary`
- `/agent research summarize inventory risks`

## Provider keys

Add keys in **Providers** or in `.env`:

- `OPENAI_API_KEY`
- `ANTHROPIC_API_KEY`
- `GOOGLE_API_KEY`
- `XAI_API_KEY`
- `OLLAMA_BASE_URL`
- `OPENAI_COMPATIBLE_BASE_URL` and `OPENAI_COMPATIBLE_API_KEY`

Luna never hardcodes credentials. Saved keys are masked in API responses.

## Tests

```bash
cd backend
pytest -q

cd ../frontend
npm run typecheck
npm run build
```

## Security

Read [SECURITY.md](SECURITY.md) before exposing Luna beyond localhost. Set `LUNA_API_KEY` for remote use, keep `.env` private, and treat the local SQLite database as sensitive.

## Project layout

```text
backend/                 FastAPI application and tests
frontend/                React + TypeScript UI
data/                    Local SQLite database and uploads (gitignored)
.github/workflows/ci.yml CI for pytest and frontend build
Dockerfile
docker-compose.yml
```

## License

MIT. See [LICENSE](LICENSE).
