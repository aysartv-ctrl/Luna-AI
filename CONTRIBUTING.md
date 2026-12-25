# Contributing to Luna AI

## Setup

1. Fork and clone the repository.
2. Install `requirements.txt` in a virtualenv.
3. Run `npm install` in `frontend/`.
4. Copy `.env.example` to `.env`. Never commit secrets or `data/luna.db`.

## Checks

```bash
cd backend && pytest -q
cd ../frontend && npm run typecheck && npm test && npm run build
```

## Guidelines

- Preserve the MIT license.
- Keep Demo Mode labeled.
- Do not log API keys or session tokens.
- Add tests for backend behavior you change.
- Use the pull request template.
