"""Background worker for the persistent agent task queue."""

from __future__ import annotations

import threading
import time

from app.config import get_settings
from app.database import SessionLocal
from app.services.agents import queued_task_ids, recover_interrupted, run_tasks_parallel
from app.services.context import get_personality


_stop = threading.Event()
_thread: threading.Thread | None = None


def _loop() -> None:
    while not _stop.is_set():
        db = SessionLocal()
        try:
            recover_interrupted(db)
            personality = get_personality(db)
            limit = int(getattr(personality, "agent_max_concurrent", 2) or 2)
            ids = queued_task_ids(db, max(1, limit))
        finally:
            db.close()
        if ids:
            run_tasks_parallel(SessionLocal, ids)
        else:
            _stop.wait(0.75)


def start_agent_worker() -> None:
    global _thread
    settings = get_settings()
    if not settings.luna_agent_worker:
        return
    if _thread and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(target=_loop, name="luna-agent-worker", daemon=True)
    _thread.start()


def stop_agent_worker() -> None:
    _stop.set()
    if _thread:
        _thread.join(timeout=2)
