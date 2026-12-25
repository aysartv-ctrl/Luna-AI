"""Controlled multi-agent queue with permission and approval gates."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import AgentLog, AgentPermission, AgentTask, utcnow
from app.logging_setup import redact_text


SENSITIVE_HINTS = ("delete", "remove", "wipe", "drop", "transfer", "pay", "destroy", "overwrite")


def get_permissions(db: Session, agent_type: str) -> AgentPermission:
    row = db.query(AgentPermission).filter(AgentPermission.agent_type == agent_type).first()
    if row is None:
        row = AgentPermission(agent_type=agent_type)
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def add_log(db: Session, task: AgentTask, message: str, level: str = "info") -> None:
    db.add(AgentLog(task_id=task.id, level=level, message=redact_text(message)))
    db.commit()


def enqueue_task(
    db: Session,
    agent_type: str,
    title: str,
    instructions: str,
    sensitive: bool = False,
    destructive: bool = False,
) -> AgentTask:
    permissions = get_permissions(db, agent_type)
    looks_sensitive = sensitive or destructive or any(hint in instructions.lower() for hint in SENSITIVE_HINTS)
    requires_approval = bool(
        destructive
        or (looks_sensitive and permissions.require_approval_for_sensitive)
        or (destructive and not permissions.can_delete)
    )
    if destructive and not permissions.can_delete:
        requires_approval = True

    status = "awaiting_approval" if requires_approval else "queued"
    task = AgentTask(
        agent_type=agent_type,
        title=title,
        instructions=instructions,
        status=status,
        sensitive=looks_sensitive,
        requires_approval=requires_approval,
        approved=not requires_approval,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    add_log(db, task, f"Task queued for {agent_type} agent.")
    if requires_approval:
        add_log(db, task, "Sensitive or destructive action requires explicit human approval.", "warning")
    return task


def approve_task(db: Session, task: AgentTask, approved: bool, note: str = "") -> AgentTask:
    if task.status not in {"awaiting_approval", "queued"}:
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


def _demo_result(task: AgentTask) -> str:
    templates = {
        "research": (
            "Demo research notes:\n"
            f"- Restated the question: {task.instructions}\n"
            "- Listed assumptions and open questions.\n"
            "- Suggested sources the user can verify independently.\n"
            "This is simulated local output, not a live web search or model response."
        ),
        "coding": (
            "Demo coding plan:\n"
            f"- Goal: {task.instructions}\n"
            "- Proposed a small, testable change.\n"
            "- Included a sample snippet for illustration only.\n\n"
            "```python\n"
            "def example() -> str:\n"
            "    return 'demo'\n"
            "```\n"
            "This is simulated local output, not a real coding model."
        ),
        "planning": (
            "Demo plan:\n"
            f"1. Clarify the outcome for: {task.instructions}\n"
            "2. Break the work into small tasks.\n"
            "3. Identify blockers and a review point.\n"
            "This is simulated local output."
        ),
        "business_analysis": (
            "Demo business analysis:\n"
            f"- Focus: {task.instructions}\n"
            "- Reviewed locally stored income, expenses, debts, customers, and inventory.\n"
            "- Recommended checking the Business page for exact figures.\n"
            "This is simulated local output."
        ),
        "task_execution": (
            "Demo task execution report:\n"
            f"- Requested work: {task.instructions}\n"
            "- No destructive action was performed.\n"
            "- Sensitive steps remain behind the approval gate.\n"
            "This is simulated local output."
        ),
    }
    return templates.get(task.agent_type, "Demo agent completed a simulated run.")


def run_task(db: Session, task: AgentTask) -> AgentTask:
    permissions = get_permissions(db, task.agent_type)
    if task.status == "awaiting_approval" or (task.requires_approval and not task.approved):
        add_log(db, task, "Execution blocked until a human approves this task.", "warning")
        task.status = "awaiting_approval"
        db.commit()
        db.refresh(task)
        return task
    if task.status in {"completed", "rejected", "cancelled"}:
        return task
    if not permissions.can_read:
        task.status = "failed"
        task.result = "Agent does not have read permission."
        db.commit()
        add_log(db, task, task.result, "error")
        db.refresh(task)
        return task
    if task.sensitive and not permissions.can_write and task.agent_type == "task_execution":
        task.status = "awaiting_approval"
        task.requires_approval = True
        db.commit()
        add_log(db, task, "Write permission is disabled; approval is required.", "warning")
        db.refresh(task)
        return task

    task.status = "running"
    task.progress = 25
    db.commit()
    add_log(db, task, "Agent started a local demonstration run.")

    task.progress = 70
    db.commit()
    add_log(db, task, "Collected local context and applied permission checks.")

    task.result = _demo_result(task)
    task.progress = 100
    task.status = "completed"
    task.updated_at = utcnow()
    db.commit()
    add_log(db, task, "Agent finished. Output is labeled as demonstration content when no live model is used.")
    db.refresh(task)
    return task
