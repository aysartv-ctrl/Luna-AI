# Quick start

1. Install Python 3.12 and Node 22.
2. Create a virtualenv and install `requirements.txt`.
3. Copy `.env.example` to `.env`.
4. Build the frontend with `npm install && npm run build` in `frontend/`.
5. Start the backend:

```bash
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

6. Open `http://127.0.0.1:8000`.

Demo Mode works with no API keys. Add provider keys in **Providers** when you want live model output.

For a remote deployment, set `LUNA_AUTH_REQUIRED=true` or `LUNA_API_KEY`, and set `LUNA_ENCRYPTION_KEY`.
