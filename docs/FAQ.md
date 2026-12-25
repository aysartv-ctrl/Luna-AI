# FAQ

## Does Luna need a GPU?

No. Cloud providers run remotely. Local Ollama models are optional and depend on model size and RAM.

## What is Demo Mode?

Demo Mode is a local simulator. It does not call OpenAI, Anthropic, Groq, or any other paid API. The UI labels those replies as Demo / Simulated.

## Where are API keys stored?

Keys saved in the UI are encrypted with Fernet and stored in the local SQLite database. The API never returns a full key after save.

## Why does Windows SmartScreen warn me?

The public beta installers are unsigned. Verify `SHA256SUMS.txt`, then choose **More info** → **Run anyway** if you trust the download source.

## Are desktop installers available yet?

The release workflow is in the repository. Installer binaries are verified only after GitHub Actions compiles them on `windows-latest`, `macos-latest`, and `ubuntu-latest`.

## Where is my data?

Desktop builds store data in the OS app-data folder listed in [INSTALL.md](INSTALL.md). Browser and Docker builds use `data/` or the Docker volume.

## Can I set a spending cap?

Yes. Settings includes daily and monthly USD limits that block live calls after the estimated spend reaches the cap.

## How do I uninstall cleanly?

Uninstall the desktop app, then delete the app-data folder if you also want to remove conversations and business records.
