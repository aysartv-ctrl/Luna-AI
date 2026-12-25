# Security Policy

## Supported versions

Security fixes are applied to the latest `main` branch.

## Reporting a vulnerability

Please open a private report with the repository owner if you find a vulnerability. Do not file a public issue that includes secrets, exploit details, or personal data.

## Security architecture

Luna AI is designed as a local-first assistant.

- **Secrets**: API keys come from environment variables or the local settings UI. They are never hardcoded. Provider list endpoints return only a masked key.
- **Authentication**: If `LUNA_API_KEY` is set, API routes except `/api/health` require `Authorization: Bearer <token>` or `X-API-Key`. Local single-user mode leaves auth off.
- **Database**: SQLAlchemy ORM and bound parameters are used for persistence. User search strings are treated as values, not SQL.
- **Uploads**: Files are limited by extension, MIME type, size, sanitized filename, and magic bytes for images and PDFs. Stored names are random UUIDs. Uploaded files are never executed.
- **XSS**: The UI renders Markdown with `rehype-sanitize`. Raw HTML from chat or notes is not trusted.
- **Logging**: Log messages pass through a redacting filter for common secret patterns. Provider errors are truncated and do not include request headers.
- **Agents**: Agents have explicit permissions. Destructive or sensitive tasks enter `awaiting_approval` and cannot run until a human approves them. Current agent execution is local and does not perform destructive filesystem or payment actions.
- **Demo Mode**: Simulated replies are labeled in the API metadata, the chat banner, and the message text.

## Known limitations

- SQLite data and uploaded files are stored unencrypted on disk. Protect the host and backups.
- Provider API keys saved in the UI are stored in the local SQLite database. Anyone with filesystem access can read them.
- Optional auth is a shared bearer token, not a full multi-user identity system.
- The browser stores the optional API token in `localStorage`.
- Live provider calls send conversation text to the selected third-party API.
- Agent runs in this release produce controlled local demonstration output. They do not browse the live web or execute arbitrary shell commands.
- CORS defaults include local development origins. Tighten `CORS_ORIGINS` before remote deployment.
- Demo Mode can write local todos, memories, and sample finance rows when you use the documented demo commands.

## Deployment checklist

1. Copy `.env.example` to `.env` and keep `.env` out of git.
2. Set a strong `LUNA_API_KEY` if the server is reachable by anyone else.
3. Restrict `CORS_ORIGINS` to the real frontend origin.
4. Serve over HTTPS when not on localhost.
5. Back up `data/` securely and do not publish the SQLite file.
