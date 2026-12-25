#!/usr/bin/env python3
"""Automated Docker deployment verification for Luna AI."""

from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.error
import urllib.request


IMAGE = "luna-ai:verify"
NAME = "luna-ai-verify"
VOLUME = "luna-ai-verify-data"
BASE = "http://127.0.0.1:18080"


def run(args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    print("+", " ".join(args), flush=True)
    return subprocess.run(args, check=check, text=True, capture_output=True)


def http(method: str, path: str, payload: dict | None = None, timeout: float = 10) -> tuple[int, dict | str]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        BASE + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if payload is not None else {},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
            try:
                return response.status, json.loads(body)
            except json.JSONDecodeError:
                return response.status, body
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def wait_health(seconds: int = 40) -> dict:
    deadline = time.time() + seconds
    last = ""
    while time.time() < deadline:
        try:
            status, body = http("GET", "/api/health")
            if status == 200 and isinstance(body, dict) and body.get("status") == "ok":
                return body
            last = str(body)
        except Exception as exc:  # noqa: BLE001
            last = str(exc)
        time.sleep(1)
    raise SystemExit(f"health check failed: {last}")


def start_container() -> None:
    run(["docker", "rm", "-f", NAME], check=False)
    run(
        [
            "docker",
            "run",
            "-d",
            "--name",
            NAME,
            "-p",
            "18080:8000",
            "-v",
            f"{VOLUME}:/app/data",
            IMAGE,
        ]
    )
    wait_health()


def main() -> None:
    run(["docker", "volume", "rm", "-f", VOLUME], check=False)
    run(["docker", "build", "-t", IMAGE, "."])

    print("1. clean startup and health")
    start_container()
    health = wait_health()
    assert health["status"] == "ok"

    print("2. sqlite persistence across stop/restart")
    status, created = http("POST", "/api/memories", {"content": "docker-persist-marker"})
    assert status == 200, created
    run(["docker", "stop", NAME])
    run(["docker", "start", NAME])
    wait_health()
    status, memories = http("GET", "/api/memories")
    assert status == 200
    assert any(item.get("content") == "docker-persist-marker" for item in memories)  # type: ignore[union-attr]

    print("3. backup export and restore roundtrip")
    boundary = "----lunaverify"
    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="passphrase"\r\n\r\n'
        "verify-pass-1\r\n"
        f"--{boundary}--\r\n"
    ).encode("utf-8")
    request = urllib.request.Request(
        BASE + "/api/backup/export",
        data=body,
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        blob = response.read()
    assert blob.startswith(b"LUNABAK1"), blob[:16]
    status, _ = http("POST", "/api/memories", {"content": "docker-after-backup"})
    assert status == 200
    restore_body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="passphrase"\r\n\r\n'
        "verify-pass-1\r\n"
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="file"; filename="luna-backup.luna"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode("utf-8") + blob + f"\r\n--{boundary}--\r\n".encode("utf-8")
    restore_req = urllib.request.Request(
        BASE + "/api/backup/restore",
        data=restore_body,
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(restore_req, timeout=30) as response:
        restored = json.loads(response.read().decode("utf-8"))
    assert restored.get("restored_files", 0) >= 1
    run(["docker", "restart", NAME])
    wait_health()
    status, memories = http("GET", "/api/memories")
    contents = [item.get("content") for item in memories]  # type: ignore[union-attr]
    assert "docker-persist-marker" in contents
    assert "docker-after-backup" not in contents

    print("4. recovery after SIGKILL")
    run(["docker", "kill", "-s", "KILL", NAME])
    run(["docker", "start", NAME])
    health = wait_health()
    assert health["status"] == "ok"
    status, memories = http("GET", "/api/memories")
    assert any(item.get("content") == "docker-persist-marker" for item in memories)  # type: ignore[union-attr]

    print("5. clean SIGTERM shutdown")
    run(["docker", "stop", "-t", "15", NAME])
    inspect = run(["docker", "inspect", "-f", "{{.State.ExitCode}} {{.State.Status}}", NAME])
    print(inspect.stdout.strip())
    run(["docker", "start", NAME])
    wait_health()
    print("docker verification passed")


if __name__ == "__main__":
    try:
        main()
    finally:
        run(["docker", "rm", "-f", NAME], check=False)
        run(["docker", "volume", "rm", "-f", VOLUME], check=False)
        sys.stdout.flush()
