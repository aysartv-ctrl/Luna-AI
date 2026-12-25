# Install Luna AI (public beta)

Luna AI public beta installers are unsigned. Windows SmartScreen, macOS Gatekeeper, and Linux desktop environments will warn before first launch. Verify downloads with `SHA256SUMS.txt` from the same GitHub pre-release.

Desktop installers are produced by `.github/workflows/release-desktop.yml` on native GitHub runners. Until that workflow finishes for a tag, treat installer binaries as unverified.

## Windows 10/11 (priority)

1. Download the NSIS `.exe` or WiX `.msi` installer and `SHA256SUMS.txt`.
2. In PowerShell:

```powershell
Get-FileHash .\LunaAI_*.exe -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
```

3. If SmartScreen appears, choose **More info** → **Run anyway** only after the hash matches.
4. The installer creates Desktop and Start Menu shortcuts.
5. Launch **Luna AI**. No terminal commands are required. The app starts the bundled `luna-backend` sidecar on a free localhost port.

User data lives in `%APPDATA%\LunaAI` and is kept across upgrades.

### Uninstall

Use **Settings → Apps → Luna AI**. The uninstaller stops the backend and asks whether to delete `%APPDATA%\LunaAI`. Choose **No** to keep conversations, keys, and business records.

## macOS

1. Download the `.dmg` and `SHA256SUMS.txt`.
2. Verify:

```bash
shasum -a 256 Luna*.dmg
cat SHA256SUMS.txt
```

3. Gatekeeper may block the unsigned beta. Right-click the app → **Open**, or allow it in **Privacy & Security**.
4. Data directory: `~/Library/Application Support/LunaAI`.

## Linux

1. Download the `.AppImage` or `.deb` plus `SHA256SUMS.txt`.
2. Verify:

```bash
sha256sum Luna*.AppImage Luna*.deb
cat SHA256SUMS.txt
```

3. AppImage:

```bash
chmod +x Luna*.AppImage
./Luna*.AppImage
```

4. Debian/Ubuntu package:

```bash
sudo apt install ./luna-ai_*.deb
```

5. Data directory: `~/.local/share/luna-ai`.

## Browser / Docker

See [QUICKSTART.md](QUICKSTART.md) and the repository `Dockerfile`. Docker verification runs in `.github/workflows/verify-docker.yml`.
