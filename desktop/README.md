# Luna AI desktop packaging

Luna AI can run in a browser or as a desktop app. The packaged app starts a bundled FastAPI sidecar and does not require terminal commands.

## What this folder contains

- `src-tauri/` — Tauri 2 project
- The release workflow builds a PyInstaller `luna-backend` sidecar and embeds it with Tauri `externalBin`

## Zero-terminal launch

On start, the desktop shell:

1. Chooses a free localhost port
2. Starts `luna-backend` with `LUNA_DATA_DIR` set to the OS app-data folder
3. Waits for `/api/health`
4. Points the WebView at that local backend
5. Stops the backend on exit

Data directories:

- Windows: `%APPDATA%\LunaAI`
- macOS: `~/Library/Application Support/LunaAI`
- Linux: `~/.local/share/luna-ai`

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

Desktop binaries must be built on the target operating system. Use `.github/workflows/release-desktop.yml`.

| Target | CI runner | Artifacts |
| --- | --- | --- |
| Windows 10/11 x64 | `windows-latest` | NSIS `.exe` and WiX `.msi` |
| macOS | `macos-latest` | `.dmg` |
| Linux | `ubuntu-latest` | `.AppImage` and `.deb` |

Installer binaries are verified only after that workflow compiles them. Local `cargo check` does not produce installers.

## Browser deployment

```bash
cd frontend && npm run build
cd ../backend && uvicorn app.main:app --host 127.0.0.1 --port 8000
```
