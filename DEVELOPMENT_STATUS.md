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

### Polish pass against Phase 2 reference deliverables
- Cost tracker and model catalog now use the verified Dec 2026 model IDs, per-1M rates, context windows, and fallback chains
- Inventory rejects negative quantities and duplicate SKUs
- Chat accepts multiple files and can remove an attachment before send
- Memory delete asks for confirmation; empty searches return no false matches; Arabic tokens are searchable
- XCD/USD conversion uses a configurable 2.70 peg, half-up rounding, and base-currency P&L
- CSV export includes a UTF-8 BOM plus sales and supplier rows
- Security headers, stronger log redaction, SQLite busy timeout, and dependency audits
- Tauri v2 config includes Windows NSIS/MSI, macOS DMG, and Linux deb/AppImage targets
- Community templates, quick start, architecture notes, and good-first-issue list updated

### Phase 3 Step 1
- Confirmed the MIT `LICENSE` is unchanged
- Scanned tracked files for committed credentials and personal data
- Pillow remains only as an `fpdf2` dependency; TIFF decoding and `ImageMath` are disabled, and uploaded images are not parsed with Pillow

## Current

The Phase 3 Step 1 hardening pass is on `cursor/luna-ai-755c` and proposed in PR #1. It is not merged to `main`.

## Test results from this environment

- `cd backend && pytest -q` → 45 passed
- `cd frontend && npm run typecheck` → passed
- `cd frontend && npm test` → 1 passed
- `cd frontend && npm run build` → passed
- `cd frontend && npm run test:e2e` → 1 passed
- `pip-audit -r requirements.txt` → Found 1 known vulnerability in pillow 13.0.0 (`GHSA-rr9w-vmjp-9cg9`); no PyPI fix is published yet
- `pip-audit -r requirements.txt --ignore-vuln GHSA-rr9w-vmjp-9cg9` → No known vulnerabilities found, 1 ignored
- `cd frontend && npm audit --omit=dev --audit-level=high` → found 0 vulnerabilities
- Live `/api/health` → version 2.0.0, Demo Mode
- Live response headers include `nosniff`, `DENY`, and the same-origin CSP

## Known issues

- Pillow 13.0.0 advisory GHSA-rr9w-vmjp-9cg9 has no published PyPI fix yet. Exposure is mitigated by not parsing uploads with Pillow, disabling TIFF and ImageMath, and generating text-only PDFs. Residual risk is a future code path that re-enables those Pillow features on untrusted images.
- Frontend production bundle is larger than 500 kB
- SQLite application data is not fully encrypted at rest
- Session passwords use PBKDF2-SHA256, not Argon2id
- Full accounting features from the business spec (aging, split tender, WAC stock ledger) are not all implemented

## Blocked features

- Docker image build: Docker daemon is unavailable in this VM
- Live provider calls: no authorized OpenAI, Anthropic, Gemini, or xAI credentials were present
- Desktop installer binaries: Windows and macOS require native CI runners; Linux Tauri builds also need WebKitGTK, which is not installed here

## Next priorities

1. Run the desktop workflow on native GitHub runners
2. Upgrade Pillow to 13.1.0 or later when that release is published on PyPI, then re-run `pip-audit` without the current ignore
3. Add optional LLM synthesis after local agent tool execution
