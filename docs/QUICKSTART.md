# Quick start

Luna AI runs on Windows 10/11, macOS, or Linux. A CPU-only PC with 16 GB RAM is enough. Cloud AI does not need a dedicated GPU.

## Prerequisites

- Python 3.12
- Node.js 22
- Optional: Ollama at `http://127.0.0.1:11434`

## Setup

1. Clone `https://github.com/aysartv-ctrl/Luna-AI.git`.
2. Create a virtualenv and install `requirements.txt`.
3. Copy `.env.example` to `.env`. Leave provider keys blank to start in Demo Mode.
4. Build the frontend with `npm install && npm run build` in `frontend/`.
5. Start the backend:

```bash
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

6. Open `http://127.0.0.1:8000`.

Demo Mode works with no API keys. Add provider keys in **Providers** when you want live model output.

For a remote deployment, set `LUNA_AUTH_REQUIRED=true` or `LUNA_API_KEY`, and set `LUNA_ENCRYPTION_KEY`.
