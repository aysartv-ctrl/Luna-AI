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

## Current

Phase 2 is implemented on `cursor/luna-ai-755c` and proposed in PR #1. It is not merged to `main`.

## Test results from this environment

- `cd backend && pytest -q` → 35 passed
- `cd frontend && npm run typecheck` → passed
- `cd frontend && npm test` → 1 passed
- `cd frontend && npm run build` → passed
- `cd frontend && npm run test:e2e` → 1 passed
- `pip-audit -r requirements.txt --ignore-vuln GHSA-rr9w-vmjp-9cg9` → no remaining unignored findings
- Live `/api/health` → version 2.0.0, Demo Mode

## Known issues

- Pillow 13.0.0 advisory GHSA-rr9w-vmjp-9cg9 has no fixed release yet
- Frontend production bundle is larger than 500 kB
- SQLite application data is not fully encrypted at rest

## Blocked features

- Docker image build: Docker daemon is unavailable in this VM
- Live provider calls: no authorized OpenAI, Anthropic, Gemini, or xAI credentials were present
- Desktop installer binaries: Windows and macOS require native CI runners; Linux Tauri builds also need WebKitGTK, which is not installed here
- Tauri Linux compile was not executed in this VM

## Next priorities

1. Run the desktop workflow on native GitHub runners
2. Re-audit Pillow when an upstream fix is published
3. Add optional LLM synthesis after local agent tool execution
