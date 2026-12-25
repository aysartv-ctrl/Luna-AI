# Security Policy

## Supported versions

Security fixes are applied to the latest release branch.

## Reporting a vulnerability

Please report vulnerabilities privately to the repository owner. Do not include secrets, exploit payloads, or personal data in a public issue.

## Architecture

- **Credential encryption**: Provider API keys saved in the UI are encrypted with Fernet before they are written to SQLite. The encryption key comes from `LUNA_ENCRYPTION_KEY` or `data/.luna_encryption_key`, which is created with restricted permissions and kept out of git. Saved keys are returned only in masked form.
- **Backup encryption**: Encrypted backups use PBKDF2-HMAC-SHA256 with 600,000 iterations and AES-256-GCM. A wrong passphrase is rejected. The passphrase is not stored.
- **Authentication**: Local single-user mode stays open. Remote mode can use session login (`/api/auth/login`) or the bootstrap `LUNA_API_KEY`. Session tokens are stored hashed and expire.
- **Rate limiting**: API routes except `/api/health` are limited per client IP.
- **Spending limits**: Daily and monthly USD caps can block live provider calls. Demo Mode is not billed.
- **Provider connection tests**: `POST /api/providers/test` uses a short timeout. Ollama tests accept only loopback URLs.
- **Authorization for agents**: Agents have read/write/delete/network/execute flags. Destructive actions, financial mutations, and external communications require human approval (`pending_approval`).
- **Prompt injection guards**: Chat and agents reject or refuse common override phrases such as attempts to bypass approval or reveal hidden instructions.
- **File and workspace access**: Uploads are type/size/magic-byte checked. Image uploads are stored as bytes and are not decoded with Pillow. Agent file tools stay inside the workspace root and cannot read `.env`, database files, or the encryption key. Parallel agents take file-path locks before workspace writes.
- **Pillow exposure**: `pillow==13.0.0` is present only because `fpdf2` requires it. Luna application code does not import Pillow. At process start, `app.pillow_guard` sets `Image.MAX_IMAGE_PIXELS` to 16,777,216, disables the TIFF decoder, and blocks `ImageMath` eval entry points. Invoice and P&L PDFs are text-only and do not embed images.
- **Logging**: Secrets are redacted from logs. Provider errors do not include request headers.
- **Dependencies**: CI runs `pip-audit` against `requirements.txt` and the frontend runs `npm audit`.
- **Headers**: Responses set `nosniff`, `DENY` framing, `no-referrer`, and a same-origin CSP.
- **SQLite**: WAL mode, foreign keys, `busy_timeout=5000`, and `secure_delete=ON`.
- **Desktop sidecar**: The packaged app stores data in the OS app-data directory and shuts the backend down on exit. Windows builds assign the sidecar to a Job Object with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`.

## SQLite at-rest encryption investigation

Luna currently encrypts provider keys and optional backups. The SQLite file itself is not encrypted at rest.

SQLCipher can encrypt the database pages, but it adds a native dependency, complicates PyInstaller and mobile-less desktop packaging, and still needs a key-management story (OS keychain vs user passphrase). SQLCipher also changes backup/restore and forensic recovery. For the public beta, the chosen path is:

1. Keep Fernet encryption for API keys.
2. Offer passphrase-protected AES-256-GCM backups.
3. Document host disk encryption (BitLocker, FileVault, LUKS).
4. Revisit SQLCipher after signed desktop installers ship, with an opt-in passphrase unlock and a migration path from plaintext SQLite.

Until then, protect the host, the app-data directory, and exported backups.

## Remaining limitations

- SQLite application data is not encrypted at rest. Protect the host and backups.
- Provider keys use Fernet authenticated encryption. The key encryption key lives in `LUNA_ENCRYPTION_KEY` or a `0600` file outside the database, not in an OS keyring.
- Session passwords use PBKDF2-SHA256 rather than Argon2id.
- The encryption key file on disk can decrypt stored API keys if an attacker can read both files.
- Session auth is a local account system, not a hosted identity provider.
- The default development bind used in docs is `127.0.0.1`. Binding to `0.0.0.0` is an operator choice and should only be done with auth enabled.
- Live provider calls send conversation text to the selected third-party API.
- Agents can read workspace files allowed by the sandbox; they do not get a general shell.
- Pillow 13.0.0 remains affected by `GHSA-rr9w-vmjp-9cg9` / `CVE-2026-137940`. The advisory describes a local crash in `ImageMath` integer divide or modulo when a mode-I image contains `INT32_MIN` and the other operand is `-1`. A crafted TIFF can supply that pixel value. The upstream advisory lists 13.1.0 as the patched release, but PyPI currently publishes only through 13.0.0, so the package cannot be upgraded yet. Residual risk: a future code path that decoded an untrusted TIFF and then ran `ImageMath` divide/modulo with `-1` could still crash the process. Current mitigations keep that path closed: TIFF uploads are rejected, uploaded images are not parsed with Pillow, TIFF decoding is disabled, `ImageMath` is blocked, and PDFs do not embed images. CI continues to ignore this advisory until a fixed Pillow release is published.
- Desktop installers in this beta are unsigned.

## Deployment checklist

1. Copy `.env.example` to `.env` and keep secrets out of git.
2. Set `LUNA_ENCRYPTION_KEY` and enable auth for remote use.
3. Restrict `CORS_ORIGINS`.
4. Serve over HTTPS outside localhost.
5. Back up `data/` securely, preferably with the encrypted backup export.
