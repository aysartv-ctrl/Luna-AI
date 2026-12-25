# Development Status

## Completed

### Phase 1
- Local-first FastAPI + React assistant with Demo Mode, chat, memory, business, productivity, and a controlled agent queue

### Phase 2
- Encrypted provider keys, session auth, rate limiting, and injection/workspace guards
- Provider fallback, context summarization, and usage/cost tracking
- Semantic memory search, duplicate detection, retention, import/export
- Multi-step agents with real local tools, parallel execution, and recovery
- Business suppliers, sales, invoices, P&L, CSV/PDF, USD/XCD
- Workspace UI pages for files, usage, folders, and login
- Desktop packaging files and native-runner workflow
- Expanded tests, CI, screenshots, and documentation

### Phase 3 public beta work on this branch
- Tauri sidecar packaging files, PyInstaller spec, and `.github/workflows/release-desktop.yml`
- Docker verification workflow and `scripts/verify_docker.py`
- Groq adapter, mocked provider tests, connection testing, spend limits, and Demo/Live labels
- Persistent agent queue controls, checkpoints, file locks, and crash recovery
- Encrypted backups, receivables aging, split tender, and invoice reconciliation
- Public beta documentation pack and measured `PERFORMANCE.md`

## Honest verification status

- Desktop installers are **verified only after GitHub Actions compiles them** on `windows-latest`, `macos-latest`, and `ubuntu-latest`. This environment produced a Linux PyInstaller sidecar and `cargo check` succeeded after WebKitGTK was installed. Windows and macOS installer binaries were not compiled here.
- The Linux sidecar health check returned `version: 3.0.0-beta.1` and `demo_mode: true`.
- Live OpenAI, Anthropic, Groq, and Ollama calls were **not** executed against paid APIs. Provider behavior is covered by mocked tests.
- Local Docker verification was run with `sudo python3 scripts/verify_docker.py` and printed `docker verification passed`. GitHub Actions will re-run the same script on pull requests.

## Test results from this environment

- `cd backend && pytest -q` → 77 passed
- `cd frontend && npm run typecheck` → passed
- `cd frontend && npm test` → 1 passed
- `cd frontend && npm run build` → passed
- `cd frontend && npm run test:e2e` → 1 passed
- `cd desktop/src-tauri && cargo check` → passed
- PyInstaller produced `dist/luna-backend`; frozen sidecar `/api/health` returned version `3.0.0-beta.1`
- `sudo python3 scripts/verify_docker.py` → docker verification passed
- `python scripts/benchmark_perf.py` → startup 1303.0 ms, RSS 122.14 MB, idle CPU 0.5%, frontend bundle 1,464,344 bytes

## Known issues

- Pillow 13.0.0 advisory GHSA-rr9w-vmjp-9cg9 has no published PyPI fix yet
- Frontend production bundle is larger than 500 kB
- SQLite application data is not fully encrypted at rest
- Session passwords use PBKDF2-SHA256, not Argon2id
- Desktop installers are unsigned
- Performance numbers in `PERFORMANCE.md` were measured on a Linux cloud VM, not the Ryzen 5 2600 Windows 11 target PC

## Next priorities

1. Let GitHub Actions compile and attach native installers
2. Code-sign Windows and macOS builds
3. Upgrade Pillow when 13.1.0 or later is published on PyPI
