# Troubleshooting

## The desktop window opens but stays blank

Wait up to 45 seconds for the bundled backend health check. If it still fails, confirm no leftover `luna-backend` process is stuck, then relaunch. Data remains in the OS app-data folder.

## Port already in use

The desktop app picks a free localhost port automatically. Browser/dev mode uses port 8000. Stop the other process or change the port.

## SmartScreen, Gatekeeper, or AppImage warnings

These are expected for unsigned beta builds. Verify `SHA256SUMS.txt` first. See [INSTALL.md](INSTALL.md).

## Provider test fails

- Confirm the key was saved or pasted into **Test Connection**.
- 401 means the key was rejected.
- 429 means the provider rate-limited the request.
- Ollama tests fail if the URL is not loopback or Ollama is not running.

## Live chat falls back to Demo Mode

The selected provider is disabled, missing a key, over a spending limit, or returned an error. Check **Providers**, **Usage**, and **Settings**.

## Agent task stays in pending approval

Sensitive or destructive instructions wait for **Approve** or **Reject**.

## Backup restore fails

Use the same passphrase that created the `.luna` file. A wrong passphrase is rejected and does not overwrite data.

## Docker container loses data

Confirm the `/app/data` volume is mounted. `docker-compose.yml` uses the `luna-data` volume.

## Forgot where files are stored

See the data-location table in [USER_MANUAL.md](USER_MANUAL.md).
