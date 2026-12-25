# Luna AI user manual

## First launch

Open Luna AI from the desktop shortcut or `http://127.0.0.1:8000`. Demo Mode works with no API keys. Simulated replies are labeled **Demo / Simulated**. Live provider replies are labeled **Live AI**.

## Chat

- Choose a provider and model.
- Attach text, PDF, or image files.
- Edit, regenerate, export Markdown/JSON, and organize conversations into folders.

## Providers and keys

Open **Providers**. Paste a key, save, then use **Test Connection**. Saved keys are encrypted locally and shown only in masked form. Use **Clear key** to remove a stored key.

Supported live adapters in this beta include OpenAI, Anthropic, Groq, Ollama, Gemini, xAI Grok, and OpenAI-compatible servers.

Ollama connection tests accept only loopback URLs such as `http://127.0.0.1:11434`.

## Spending limits

Open **Settings** and set daily or monthly USD limits. Luna checks estimated usage before a live provider call. Demo Mode is not billed. A limit of `0` disables that guard.

## Memory and personality

Save durable facts in **Memory**. Personality controls tone, default provider, fallbacks, and retention.

## Business

Track customers, suppliers, inventory, sales, invoices, P&L, and USD/XCD conversion at the 2.70 peg. Issue invoices, record split-tender payments (`cash`, `card`, `bank_transfer`, `store_credit`), and review receivables aging buckets: Current, 1-30, 31-60, 61-90, and 90+.

## Agents

Queue a task, approve sensitive work, then run, pause, resume, or cancel. Interrupted tasks are recovered after an unexpected shutdown.

## Backups

In **Settings**, export an encrypted backup with a passphrase of at least 8 characters. Restore requires the same passphrase. A wrong passphrase is rejected.

## Data locations

| Platform | Directory |
| --- | --- |
| Windows desktop | `%APPDATA%\LunaAI` |
| macOS desktop | `~/Library/Application Support/LunaAI` |
| Linux desktop | `~/.local/share/luna-ai` |
| Repository / Docker | `data/` or the `/app/data` volume |
