# Roadmap

## Public beta (Phase 3)

- Native GitHub Actions installers for Windows NSIS/MSI, macOS DMG, and Linux AppImage/deb
- Bundled backend sidecar so the desktop app launches with no terminal
- Docker verification for persistence, backup, SIGKILL recovery, and SIGTERM shutdown
- Live provider connection tests, spend limits, and Demo vs Live labeling
- Persistent agent queue with pause/resume/cancel, file locks, and approval gates
- Encrypted backups, receivables aging, split tender, and invoice reconciliation

## Next

- Code-sign Windows and macOS installers
- Optional SQLCipher or OS-level disk encryption guidance for SQLite at rest
- Upgrade Pillow when a fixed 13.1.0+ wheel is published on PyPI
- Code-split the frontend bundle
- Hosted multi-user identity if Luna is offered as a shared service

## Later

- Additional official providers
- Richer invoice templates
- Optional local GPU acceleration for Ollama on machines that have it
