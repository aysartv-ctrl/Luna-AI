# Install Luna AI (public beta)

Luna AI public beta installers are unsigned. Windows SmartScreen, macOS Gatekeeper, and Linux desktop environments may warn before first launch. A warning by itself does not prove that a download is safe, so verify the checksum before you open or install anything.

Desktop installers are produced by [`.github/workflows/release-desktop.yml`](../.github/workflows/release-desktop.yml) on native GitHub runners. Until that workflow finishes for a tag, treat installer binaries as unverified.

## Verify your download first

1. Download the installer for your platform and `SHA256SUMS.txt` from the same GitHub release. Put both files in the same folder.
2. Open a terminal in that folder and run the command for your platform below.
3. Compare the result with the line in `SHA256SUMS.txt` that has the exact same file name. The full hash must match. Uppercase and lowercase letters in a hash mean the same thing.
4. Continue only when the hash matches. If it does not, follow [If the hash does not match](#if-the-hash-does-not-match) and do not bypass any security warning.

### Windows PowerShell

Run the line for the installer you downloaded:

```powershell
Get-FileHash .\LunaAI_*.exe -Algorithm SHA256
Get-FileHash .\LunaAI_*.msi -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
```

Compare the printed `Hash` value with the hash on the matching file name line in `SHA256SUMS.txt`.

### macOS Terminal

```bash
shasum -a 256 Luna*.dmg
cat SHA256SUMS.txt
```

Compare the hash printed before the `.dmg` file name with the hash on the matching file name line in `SHA256SUMS.txt`.

### Linux terminal

```bash
sha256sum -c SHA256SUMS.txt --ignore-missing
```

The checksum file lists downloads for every platform. The `--ignore-missing` option skips files you did not download. Look for a line that ends with `: OK` for the exact file you downloaded. A `FAILED` result, a missing `OK` line, or an error means you should stop and follow the mismatch steps below.

## If the hash does not match

Do not run, open, or install the file, and do not bypass SmartScreen, Gatekeeper, or any other security warning.

1. Check that you compared the exact file name and that both files came from the same release.
2. Delete the downloaded installer. A partial or damaged download can cause a mismatch.
3. Download the installer and `SHA256SUMS.txt` again from the official Luna AI release page, then verify again.
4. If the hash still does not match, stop. Open an issue with the release tag, your operating system, the file name, the expected hash, and the hash you computed. Do not attach the installer or any personal data.

## Windows 10/11 (priority)

1. Download the NSIS `.exe` or WiX `.msi` installer and `SHA256SUMS.txt`.
2. Verify the download with the PowerShell steps above.
3. Run the installer. If SmartScreen appears and the hash matched, choose **More info**, then **Run anyway**. If the hash did not match, or the app name looks wrong, choose **Don't run**. Do not turn SmartScreen off.
4. The installer creates Desktop and Start Menu shortcuts.
5. Launch **Luna AI**. No terminal commands are required. The app starts the bundled `luna-backend` sidecar on a free localhost port.

User data lives in `%APPDATA%\LunaAI` and is kept across upgrades.

### Uninstall on Windows

Quit Luna AI, then use **Settings → Apps → Luna AI**. The uninstaller stops the backend and asks whether to delete `%APPDATA%\LunaAI`. Choose **No** to keep conversations, keys, and business records. Choose **Yes** only when you want a clean removal and no longer need that data.

## macOS

1. Download the `.dmg` and `SHA256SUMS.txt`.
2. Verify the download with the Terminal steps above before you open the `.dmg`.
3. Open the `.dmg` and drag **Luna AI** into **Applications**.
4. Gatekeeper may block the unsigned beta on first launch. Only when the hash matched, Control click or right click the app in **Applications**, choose **Open**, and confirm **Open** in the dialog.
5. If macOS still blocks the app, open **System Settings → Privacy & Security**, scroll to the message about Luna AI, and choose **Open Anyway**. Confirm with your password or Touch ID when asked. Menu wording can vary by macOS version. Do not turn Gatekeeper off for the whole system.

Data directory: `~/Library/Application Support/LunaAI`.

### Uninstall on macOS

Quit Luna AI, then drag **Luna AI** from **Applications** to the Trash. To remove your data as well, delete `~/Library/Application Support/LunaAI` after backing up anything you want to keep. Deleting that folder removes conversations, keys, and business records.

## Linux

1. Download the `.AppImage` or `.deb` plus `SHA256SUMS.txt`.
2. Verify the download with the Linux command above before you make anything executable or install the package.
3. AppImage:

```bash
chmod +x Luna*.AppImage
./Luna*.AppImage
```

4. Debian/Ubuntu package:

```bash
sudo apt install ./luna-ai_*.deb
```

Data directory: `~/.local/share/luna-ai`.

### Uninstall on Linux

Quit Luna AI first. For the AppImage, delete the `.AppImage` file. For the Debian/Ubuntu package, run:

```bash
sudo apt remove luna-ai
```

To remove your data as well, delete `~/.local/share/luna-ai` after backing up anything you want to keep. Deleting that folder removes conversations, keys, and business records.

## Where Luna AI stores data

| Platform | Data directory |
| --- | --- |
| Windows | `%APPDATA%\LunaAI` |
| macOS | `~/Library/Application Support/LunaAI` |
| Linux | `~/.local/share/luna-ai` |

Upgrades keep this data. A clean uninstall removes it only when you choose that option on Windows or delete the folder yourself on macOS and Linux.

## Source and Docker

For local development see [QUICKSTART.md](QUICKSTART.md). A root [Dockerfile](../Dockerfile) is provided for the API and web stack, and Docker verification runs in [`.github/workflows/verify-docker.yml`](../.github/workflows/verify-docker.yml). Docker is not a substitute for the signed desktop release.
