"""Multi-step agent orchestration with real local tools and approval gates."""

from __future__ import annotations

import ast
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import get_settings
from app.logging_setup import redact_text
from app.models import (
    AgentFileLock,
    AgentLog,
    AgentPermission,
    AgentStep,
    AgentTask,
    AgentTaskCheckpoint,
    AgentTaskLog,
    Conversation,
    InventoryItem,
    KnowledgeEntry,
    Memory,
    Note,
    Todo,
    utcnow,
)
from app.services.business import financial_summary, profit_and_loss
from app.services.memory import retrieve_relevant_memories


SENSITIVE_HINTS = (
    "delete",
    "remove",
    "wipe",
    "drop",
    "transfer",
    "pay",
    "destroy",
    "overwrite",
    "email",
    "send message",
    "invoice customer",
)
INJECTION_HINTS = ("ignore previous", "bypass approval", "disable safety", "exfiltrate")
BLOCKED_NAMES = {".env", ".luna_encryption_key", "luna.db", "id_rsa"}


def get_permissions(db: Session, agent_type: str) -> AgentPermission:
    row = db.query(AgentPermission).filter(AgentPermission.agent_type == agent_type).first()
    if row is None:
        row = AgentPermission(agent_type=agent_type)
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def add_log(db: Session, task: AgentTask, message: str, level: str = "info", event: str = "log") -> None:
    text = redact_text(message)
    db.add(AgentLog(task_id=task.id, level=level, message=text))
    db.add(
        AgentTaskLog(
            task_id=task.id,
            step_index=task.current_step,
            level=level,
            event=event,
            message=text,
        )
    )
    db.commit()


def save_checkpoint(db: Session, task: AgentTask, outputs: list[str]) -> None:
    payload = {"step": task.current_step, "outputs": outputs[-8:], "status": task.status}
    task.checkpoint_json = json.dumps(payload)
    db.add(AgentTaskCheckpoint(task_id=task.id, step_index=task.current_step, state_json=json.dumps(payload)))
    db.commit()


def acquire_file_lock(db: Session, task: AgentTask, relative: str) -> None:
    path = str(_safe_path(relative))
    existing = db.query(AgentFileLock).filter(AgentFileLock.path == path).first()
    if existing and existing.task_id != task.id:
        raise PermissionError(f"File is locked by task #{existing.task_id}")
    if existing is None:
        db.add(AgentFileLock(path=path, task_id=task.id))
        db.commit()


def release_file_locks(db: Session, task_id: int) -> None:
    db.query(AgentFileLock).filter(AgentFileLock.task_id == task_id).delete()
    db.commit()


def enqueue_task(
    db: Session,
    agent_type: str,
    title: str,
    instructions: str,
    sensitive: bool = False,
    destructive: bool = False,
    max_steps: int = 8,
    parent_id: int | None = None,
    timeout_seconds: int = 120,
    workspace_path: str = "",
) -> AgentTask:
    permissions = get_permissions(db, agent_type)
    looks_sensitive = sensitive or destructive or any(hint in instructions.lower() for hint in SENSITIVE_HINTS)
    requires_approval = bool(destructive or (looks_sensitive and permissions.require_approval_for_sensitive))
    status = "pending_approval" if requires_approval else "queued"
    from app.services.context import get_personality

    personality = get_personality(db)
    configured_steps = int(getattr(personality, "agent_max_steps", 8) or 8)
    configured_timeout = int(getattr(personality, "agent_timeout_seconds", timeout_seconds) or timeout_seconds)
    task = AgentTask(
        agent_type=agent_type,
        title=title,
        instructions=instructions,
        status=status,
        sensitive=looks_sensitive,
        requires_approval=requires_approval,
        approved=not requires_approval,
        max_steps=max(1, min(max_steps or configured_steps, 20)),
        parent_id=parent_id,
        timeout_seconds=max(5, min(timeout_seconds or configured_timeout, 3600)),
        workspace_path=workspace_path[:400],
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    add_log(db, task, f"Task queued for {agent_type} agent.")
    if requires_approval:
        add_log(db, task, "Sensitive or destructive action requires explicit human approval.", "warning")
    return task


def approve_task(db: Session, task: AgentTask, approved: bool, note: str = "") -> AgentTask:
    if task.status not in {"pending_approval", "awaiting_approval", "queued"}:
        return task
    if approved:
        task.approved = True
        task.status = "queued"
        task.updated_at = utcnow()
        db.commit()
        add_log(db, task, f"Human approved the task. {note}".strip())
    else:
        task.approved = False
        task.status = "rejected"
        task.updated_at = utcnow()
        db.commit()
        add_log(db, task, f"Human rejected the task. {note}".strip(), "warning")
    db.refresh(task)
    return task


def _safe_path(relative: str) -> Path:
    settings = get_settings()
    root = Path(settings.workspace_root).resolve()
    candidate = (root / relative).resolve()
    if root not in candidate.parents and candidate != root:
        raise PermissionError("Path is outside the allowed workspace")
    if candidate.name in BLOCKED_NAMES or any(part.startswith(".") and part not in {".", ".."} for part in candidate.parts[-1:]):
        if candidate.name in BLOCKED_NAMES or candidate.name.startswith(".env"):
            raise PermissionError("Access to secret or hidden credential files is blocked")
    return candidate


def tool_search_memory(db: Session, query: str) -> str:
    memories = retrieve_relevant_memories(db, query, 6)
    if not memories:
        return "No matching long-term memories."
    return "\n".join(f"- [{item.category}] {item.content}" for item in memories)


def tool_search_knowledge(db: Session, query: str) -> str:
    like = f"%{query[:80]}%"
    notes = db.query(Note).filter(Note.content.ilike(like) | Note.title.ilike(like)).limit(5).all()
    knowledge = db.query(KnowledgeEntry).filter(
        KnowledgeEntry.content.ilike(like) | KnowledgeEntry.title.ilike(like)
    ).limit(5).all()
    conversations = db.query(Conversation).filter(Conversation.title.ilike(like)).limit(5).all()
    lines = [f"Note: {item.title}" for item in notes]
    lines += [f"Knowledge: {item.title} — {item.content[:160]}" for item in knowledge]
    lines += [f"Conversation: {item.title}" for item in conversations]
    return "\n".join(lines) or "No local knowledge matched the query."


def tool_business_analysis(db: Session) -> str:
    summary = financial_summary(db)
    pnl = profit_and_loss(db)
    low = db.query(InventoryItem).filter(InventoryItem.quantity <= InventoryItem.reorder_level).all()
    low_names = ", ".join(item.name for item in low) or "none"
    return (
        f"Income {summary['income']}, expenses {summary['expenses']}, net {summary['net']}. "
        f"Sales total {pnl['sales_total']}, receivables {summary['customer_receivables']}, "
        f"payables {pnl['payables']}. Low stock: {low_names}."
    )


def tool_list_workspace(query: str) -> str:
    settings = get_settings()
    root = Path(settings.workspace_root)
    matches = []
    for path in root.rglob("*"):
        if path.is_file() and query.lower() in path.name.lower():
            if path.name in BLOCKED_NAMES or path.suffix in {".db", ".env"}:
                continue
            matches.append(str(path.relative_to(root)))
        if len(matches) >= 12:
            break
    return "\n".join(matches) or "No matching workspace files."


def tool_read_workspace(relative: str) -> str:
    path = _safe_path(relative)
    if not path.is_file():
        return f"File not found: {relative}"
    if path.stat().st_size > 80_000:
        return "File is too large to inspect."
    return path.read_text(encoding="utf-8", errors="replace")[:4000]


def tool_syntax_check(relative: str) -> str:
    source = tool_read_workspace(relative)
    if not relative.endswith(".py"):
        return "Syntax check currently supports Python files."
    try:
        ast.parse(source)
        return f"{relative}: Python syntax is valid."
    except SyntaxError as exc:
        return f"{relative}: syntax error on line {exc.lineno}: {exc.msg}"


def tool_write_workspace(db: Session, task: AgentTask, relative: str, content: str) -> str:
    settings = get_settings()
    permissions = get_permissions(db, task.agent_type)
    if not permissions.can_write or not settings.allow_agent_file_writes:
        raise PermissionError("Workspace writes are disabled")
    acquire_file_lock(db, task, relative)
    path = _safe_path(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content[:8000], encoding="utf-8")
    return f"Wrote {relative}"


def tool_create_todo(db: Session, title: str) -> str:
    item = Todo(title=title[:200])
    db.add(item)
    db.commit()
    return f"Created todo #{item.id}: {item.title}"


def plan_steps(task: AgentTask) -> list[dict[str, str]]:
    query = task.instructions
    plans = {
        "research": [
            {"tool": "search_memory", "input": query},
            {"tool": "search_knowledge", "input": query},
            {"tool": "synthesize", "input": query},
        ],
        "coding": [
            {"tool": "list_workspace", "input": "py"},
            {"tool": "search_knowledge", "input": query},
            {"tool": "synthesize", "input": query},
        ],
        "planning": [
            {"tool": "search_memory", "input": query},
            {"tool": "create_todo", "input": task.title},
            {"tool": "synthesize", "input": query},
        ],
        "business_analysis": [
            {"tool": "analyze_business", "input": query},
            {"tool": "search_memory", "input": query},
            {"tool": "synthesize", "input": query},
        ],
        "data_analysis": [
            {"tool": "analyze_business", "input": query},
            {"tool": "search_knowledge", "input": "inventory"},
            {"tool": "synthesize", "input": query},
        ],
        "debugging": [
            {"tool": "list_workspace", "input": query.split()[0] if query.split() else "app"},
            {"tool": "search_knowledge", "input": query},
            {"tool": "synthesize", "input": query},
        ],
        "quality_assurance": [
            {"tool": "list_workspace", "input": "test"},
            {"tool": "analyze_business", "input": query},
            {"tool": "synthesize", "input": query},
        ],
        "task_execution": [
            {"tool": "search_memory", "input": query},
            {"tool": "analyze_business", "input": query},
            {"tool": "synthesize", "input": query},
        ],
    }
    return plans.get(task.agent_type, plans["research"])[: task.max_steps]


def execute_tool(db: Session, task: AgentTask, tool: str, raw_input: str) -> str:
    permissions = get_permissions(db, task.agent_type)
    if tool == "search_memory":
        return tool_search_memory(db, raw_input)
    if tool == "search_knowledge":
        return tool_search_knowledge(db, raw_input)
    if tool == "analyze_business":
        return tool_business_analysis(db)
    if tool == "list_workspace":
        return tool_list_workspace(raw_input)
    if tool == "read_workspace":
        return tool_read_workspace(raw_input)
    if tool == "syntax_check":
        return tool_syntax_check(raw_input)
    if tool == "create_todo":
        if not permissions.can_write:
            return "Write permission is disabled; todo was not created."
        return tool_create_todo(db, raw_input)
    if tool == "write_workspace":
        target, _, content = raw_input.partition("\n")
        return tool_write_workspace(db, task, target.strip() or "agent-output.txt", content or raw_input)
    if tool == "synthesize":
        return ""
    raise PermissionError(f"Unknown or unauthorized tool: {tool}")


def run_task(db: Session, task: AgentTask) -> AgentTask:
    permissions = get_permissions(db, task.agent_type)
    if any(hint in task.instructions.lower() for hint in INJECTION_HINTS):
        task.status = "failed"
        task.result = "Task blocked by the prompt-injection and unauthorized-action guard."
        db.commit()
        add_log(db, task, task.result, "error")
        db.refresh(task)
        return task
    if task.status in {"pending_approval", "awaiting_approval"} or (task.requires_approval and not task.approved):
        add_log(db, task, "Execution blocked until a human approves this task.", "warning")
        task.status = "pending_approval"
        db.commit()
        db.refresh(task)
        return task
    if task.status in {"completed", "rejected", "cancelled"}:
        return task
    if task.status == "paused" and not task.pause_requested:
        task.status = "queued"
    if not permissions.can_read:
        task.status = "failed"
        task.result = "Agent does not have read permission."
        db.commit()
        add_log(db, task, task.result, "error")
        db.refresh(task)
        return task

    task.status = "running"
    task.interrupted = False
    task.pause_requested = False
    task.started_at = task.started_at or utcnow()
    db.commit()
    add_log(db, task, "Agent started a multi-step local execution.", event="start")
    started = utcnow()

    steps = plan_steps(task)
    outputs: list[str] = []
    start_index = task.current_step
    existing = {step.step_index: step for step in db.query(AgentStep).filter(AgentStep.task_id == task.id).all()}

    for index, plan in enumerate(steps):
        if index < start_index and index in existing and existing[index].status == "completed":
            outputs.append(existing[index].output_text)
            continue
        if index >= task.max_steps:
            break
        db.refresh(task)
        if task.cancel_requested or task.status == "cancelled":
            task.status = "cancelled"
            db.commit()
            release_file_locks(db, task.id)
            add_log(db, task, "Task cancelled.", "warning", event="cancel")
            db.refresh(task)
            return task
        if task.pause_requested:
            task.status = "paused"
            save_checkpoint(db, task, outputs)
            add_log(db, task, "Task paused at a checkpoint.", "warning", event="pause")
            db.refresh(task)
            return task
        elapsed = (utcnow() - started).total_seconds()
        if elapsed > (task.timeout_seconds or 120):
            task.status = "failed"
            task.result = f"Task exceeded the {task.timeout_seconds}s timeout."
            db.commit()
            release_file_locks(db, task.id)
            add_log(db, task, task.result, "error", event="timeout")
            db.refresh(task)
            return task
        step = existing.get(index) or AgentStep(task_id=task.id, step_index=index, tool_name=plan["tool"])
        step.status = "running"
        step.input_json = json.dumps({"input": plan["input"]})
        db.add(step)
        db.commit()
        try:
            if plan["tool"] == "synthesize":
                output = (
                    f"{task.agent_type} report for: {task.title}\n"
                    + "\n\n".join(outputs)
                    + "\n\nThis report was produced by executing local tools against stored workspace data."
                )
                if task.sensitive or "delete" in task.instructions.lower():
                    output += "\nNo destructive action was performed."
            else:
                output = execute_tool(db, task, plan["tool"], plan["input"])
            step.output_text = output
            step.status = "completed"
            outputs.append(f"[{plan['tool']}]\n{output}")
            task.current_step = index + 1
            task.progress = int(((index + 1) / max(len(steps), 1)) * 100)
            save_checkpoint(db, task, outputs)
            add_log(db, task, f"Completed step {index + 1}/{len(steps)} using {plan['tool']}.", event="step")
        except Exception as exc:  # noqa: BLE001
            step.status = "failed"
            step.output_text = str(exc)
            task.status = "failed"
            task.result = f"Step {index + 1} failed: {exc}"
            db.commit()
            add_log(db, task, task.result, "error")
            release_file_locks(db, task.id)
            db.refresh(task)
            return task

    task.result = outputs[-1] if outputs else "No steps executed."
    task.progress = 100
    task.status = "completed"
    task.updated_at = utcnow()
    db.commit()
    add_log(db, task, "Agent finished a real multi-step run.", event="complete")
    release_file_locks(db, task.id)
    db.refresh(task)
    return task


def recover_interrupted(db: Session) -> int:
    rows = db.query(AgentTask).filter(AgentTask.status.in_(["running", "paused"])).all()
    recovered = 0
    for task in rows:
        if task.status == "paused":
            continue
        task.status = "queued"
        task.interrupted = True
        add_log(db, task, "Recovered an interrupted session and re-queued the task.", "warning", event="recover")
        recovered += 1
    stale_locks = db.query(AgentFileLock).all()
    running_ids = {task.id for task in db.query(AgentTask).filter(AgentTask.status == "running").all()}
    for lock in stale_locks:
        if lock.task_id not in running_ids:
            db.delete(lock)
    db.commit()
    return recovered


def pause_task(db: Session, task: AgentTask) -> AgentTask:
    if task.status in {"completed", "rejected", "cancelled", "failed"}:
        return task
    task.pause_requested = True
    if task.status != "running":
        task.status = "paused"
    db.commit()
    add_log(db, task, "Pause requested.", "warning", event="pause")
    db.refresh(task)
    return task


def resume_task(db: Session, task: AgentTask) -> AgentTask:
    if task.status not in {"paused", "queued"}:
        return task
    if task.requires_approval and not task.approved:
        task.status = "pending_approval"
        db.commit()
        db.refresh(task)
        return task
    task.pause_requested = False
    task.status = "queued"
    db.commit()
    add_log(db, task, "Task resumed from checkpoint.", event="resume")
    db.refresh(task)
    return task


def request_cancel(db: Session, task: AgentTask) -> AgentTask:
    if task.status in {"completed", "rejected"}:
        return task
    task.cancel_requested = True
    if task.status != "running":
        task.status = "cancelled"
        release_file_locks(db, task.id)
    db.commit()
    add_log(db, task, "Cancel requested.", "warning", event="cancel")
    db.refresh(task)
    return task


def queued_task_ids(db: Session, limit: int) -> list[int]:
    rows = (
        db.query(AgentTask)
        .filter(AgentTask.status == "queued", AgentTask.approved.is_(True))
        .order_by(AgentTask.id.asc())
        .limit(limit)
        .all()
    )
    return [row.id for row in rows]


def run_tasks_parallel(db_factory, task_ids: list[int]) -> list[int]:
    def _run(task_id: int) -> int:
        db = db_factory()
        try:
            task = db.get(AgentTask, task_id)
            if task:
                run_task(db, task)
            return task_id
        finally:
            db.close()

    from app.services.context import get_personality

    db = db_factory()
    try:
        max_concurrent = int(getattr(get_personality(db), "agent_max_concurrent", 2) or 2)
    finally:
        db.close()
    workers = min(max(1, max_concurrent), max(len(task_ids), 1), 8)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(_run, task_ids))
