# Luna AI desktop packaging

Luna AI can run in a browser or as a lightweight desktop shell.

## What this folder contains

- `src-tauri/` — Tauri 2 project that opens the local Luna workspace
- The desktop shell expects the FastAPI backend to be available at `http://127.0.0.1:8000`

## Local development

```bash
# Terminal 1
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000

# Terminal 2
cd desktop
npm install
npm run tauri dev
```

## Building installers

Desktop binaries must be built on the target operating system:

| Target | CI runner | Notes |
| --- | --- | --- |
| Windows 10/11 | `windows-latest` | Priority target. Produces `.msi` / `.exe`. |
| macOS | `macos-latest` | Produces `.dmg` / `.app`. |
| Linux | `ubuntu-latest` | Needs WebKitGTK development packages. |

This repository includes `.github/workflows/desktop.yml` for those native runners.

A 16 GB RAM machine with an older CPU is enough. Cloud AI does not need a dedicated GPU. Local Ollama models are optional and depend on the model size.

## Browser deployment

The same backend can serve the built frontend:

```bash
cd frontend && npm run build
cd ../backend && uvicorn app.main:app --host 127.0.0.1 --port 8000
```
