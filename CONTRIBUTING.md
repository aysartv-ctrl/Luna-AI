# Contributing to Luna AI

Thanks for helping improve Luna AI.

## Development setup

1. Fork and clone the repository.
2. Create a virtualenv and install `requirements.txt`.
3. Install frontend packages with `npm install` in `frontend/`.
4. Copy `.env.example` to `.env`. Do not commit secrets.

## Workflow

1. Create a branch from `main`.
2. Keep changes focused.
3. Add or update tests for backend behavior.
4. Run:

```bash
cd backend && pytest -q
cd ../frontend && npm run typecheck && npm run build
```

5. Open a pull request that describes the change, test results, and any security impact.

## Code guidelines

- Use SQLAlchemy models and parameterized queries.
- Do not log API keys, tokens, or unnecessary personal data.
- Keep Demo Mode clearly labeled.
- Prefer small, readable modules over large catch-all files.
- Preserve the MIT license.

## Reporting bugs

Include steps to reproduce, expected behavior, actual behavior, and whether Demo Mode or a live provider was used.
