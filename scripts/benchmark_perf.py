#!/usr/bin/env python3
"""Measure Luna AI backend startup, RSS, idle CPU, and frontend bundle size."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DIST = ROOT / "frontend" / "dist"


def bundle_size() -> dict[str, int]:
    total = 0
    files = 0
    if DIST.exists():
        for path in DIST.rglob("*"):
            if path.is_file():
                total += path.stat().st_size
                files += 1
    return {"bytes": total, "files": files}


def read_rss_kb(pid: int) -> int:
    status = Path(f"/proc/{pid}/status").read_text(encoding="utf-8")
    for line in status.splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1])
    return 0


def read_cpu_times(pid: int) -> tuple[int, int]:
    stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8").split()
    utime = int(stat[13])
    stime = int(stat[14])
    return utime, stime


def main() -> None:
    env = os.environ.copy()
    env["STREAM_DELAY_MS"] = "0"
    env["DATA_DIR"] = str(ROOT / "data" / "benchmark")
    env["UPLOAD_DIR"] = str(ROOT / "data" / "benchmark" / "uploads")
    env["DATABASE_URL"] = f"sqlite:///{ROOT / 'data' / 'benchmark' / 'luna.db'}"
    Path(env["DATA_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(env["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)

    started = time.perf_counter()
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8010"],
        cwd=BACKEND,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    health = None
    try:
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                with urllib.request.urlopen("http://127.0.0.1:8010/api/health", timeout=1) as response:
                    health = json.loads(response.read().decode("utf-8"))
                    break
            except Exception:
                time.sleep(0.05)
        startup_ms = (time.perf_counter() - started) * 1000
        if health is None:
            raise SystemExit("backend did not become healthy")
        time.sleep(1.0)
        rss_kb = read_rss_kb(proc.pid)
        t0 = time.perf_counter()
        cpu0 = sum(read_cpu_times(proc.pid))
        time.sleep(2.0)
        cpu1 = sum(read_cpu_times(proc.pid))
        elapsed = time.perf_counter() - t0
        ticks = os.sysconf(os.sysconf_names["SC_CLK_TCK"])
        idle_cpu_pct = ((cpu1 - cpu0) / ticks) / elapsed * 100
        result = {
            "startup_ms": round(startup_ms, 1),
            "rss_kb": rss_kb,
            "rss_mb": round(rss_kb / 1024, 2),
            "idle_cpu_percent": round(idle_cpu_pct, 2),
            "health": health,
            "frontend_bundle": bundle_size(),
            "python": sys.version.split()[0],
        }
        print(json.dumps(result, indent=2))
    finally:
        proc.send_signal(signal.SIGTERM)
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
