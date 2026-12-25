"""Desktop sidecar entrypoint for the Tauri shell."""

from __future__ import annotations

import argparse
import os

import uvicorn

from app.main import app


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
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
