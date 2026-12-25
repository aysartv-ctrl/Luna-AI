"""Desktop sidecar entrypoint for the Tauri shell."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


def _prepare_environment() -> None:
    os.environ.setdefault("LUNA_DESKTOP", "true")
    if not os.environ.get("LUNA_DATA_DIR"):
        if sys.platform == "win32":
            base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
            os.environ["LUNA_DATA_DIR"] = str(base / "LunaAI")
        elif sys.platform == "darwin":
            os.environ["LUNA_DATA_DIR"] = str(Path.home() / "Library" / "Application Support" / "LunaAI")
        else:
            xdg = os.environ.get("XDG_DATA_HOME")
            os.environ["LUNA_DATA_DIR"] = str(Path(xdg) / "luna-ai" if xdg else Path.home() / ".local" / "share" / "luna-ai")
    Path(os.environ["LUNA_DATA_DIR"]).mkdir(parents=True, exist_ok=True)


def main() -> None:
    _prepare_environment()
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.environ.get("LUNA_PORT", "8000")))
    args = parser.parse_args()

    import uvicorn
    from app.main import app

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        workers=1,
        log_level=os.getenv("LUNA_LOG_LEVEL", "info"),
        access_log=False,
        limit_concurrency=32,
        backlog=64,
    )


if __name__ == "__main__":
    main()
