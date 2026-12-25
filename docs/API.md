# API overview

All routes except `/api/health` and `/api/auth/*` require authentication when `LUNA_API_KEY` is set, `LUNA_AUTH_REQUIRED=true`, or a user account exists.

## Core

- `GET /api/health`
- `POST /api/auth/setup`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/status`
- `POST /api/chat/stream` — Server-Sent Events
- `GET/POST/PATCH/DELETE /api/conversations`
- `GET/POST/DELETE /api/conversations/folders`
- `GET/POST/PATCH/DELETE /api/memories`
- `GET /api/memories/export`, `POST /api/memories/import`
- `GET/PUT /api/personality`
- `GET/PUT /api/providers/{provider}`
- `GET /api/usage`, `GET /api/usage/records`

## Business

- `/api/business/summary`, `/pnl`, `/transactions`, `/debts`, `/customers`, `/suppliers`, `/inventory`, `/sales`, `/invoices`
- `/api/business/export.csv`, `/api/business/export.pdf`, `/api/business/invoices/{id}/pdf`

## Agents

- `POST /api/agents/tasks`
- `POST /api/agents/tasks/{id}/run`
- `POST /api/agents/tasks/{id}/approve`
- `GET /api/agents/tasks/{id}/steps`
- `POST /api/agents/run-parallel`
- `POST /api/agents/recover`

Provider keys are accepted on write and returned only in masked form.
