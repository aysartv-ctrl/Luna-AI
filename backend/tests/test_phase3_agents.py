from app.database import SessionLocal
from app.models import AgentFileLock, AgentTask, AgentTaskCheckpoint
from app.services.agents import acquire_file_lock, enqueue_task, recover_interrupted, run_task


def test_pause_resume_and_cancel_lifecycle(client):
    created = client.post(
        "/api/agents/tasks",
        json={"agent_type": "research", "title": "Pause me", "instructions": "Look up local notes"},
    ).json()
    paused = client.post(f"/api/agents/tasks/{created['id']}/pause").json()
    assert paused["status"] == "paused"
    resumed = client.post(f"/api/agents/tasks/{created['id']}/resume").json()
    assert resumed["status"] == "completed"

    other = client.post(
        "/api/agents/tasks",
        json={"agent_type": "planning", "title": "Cancel me", "instructions": "Plan a quiet afternoon"},
    ).json()
    cancelled = client.post(f"/api/agents/tasks/{other['id']}/cancel").json()
    assert cancelled["status"] == "cancelled"


def test_pending_approval_gate_and_reject(client):
    created = client.post(
        "/api/agents/tasks",
        json={
            "agent_type": "task_execution",
            "title": "Wire money",
            "instructions": "Transfer funds to the supplier",
            "sensitive": True,
        },
    ).json()
    assert created["status"] == "pending_approval"
    rejected = client.post(f"/api/agents/tasks/{created['id']}/approve", json={"approved": False, "note": "no"}).json()
    assert rejected["status"] == "rejected"


def test_checkpoints_are_persisted(client):
    created = client.post(
        "/api/agents/tasks",
        json={"agent_type": "research", "title": "Checkpoint", "instructions": "Search memory"},
    ).json()
    client.post(f"/api/agents/tasks/{created['id']}/run")
    checkpoints = client.get(f"/api/agents/tasks/{created['id']}/checkpoints").json()
    assert checkpoints
    logs = client.get(f"/api/agents/tasks/{created['id']}/logs").json()
    assert logs


def test_file_lock_blocks_second_task(client):
    db = SessionLocal()
    try:
        first = enqueue_task(db, "coding", "Lock A", "Edit the same file")
        second = enqueue_task(db, "coding", "Lock B", "Edit the same file")
        acquire_file_lock(db, first, "README.md")
        try:
            acquire_file_lock(db, second, "README.md")
            raised = False
        except PermissionError:
            raised = True
        assert raised is True
        locks = db.query(AgentFileLock).all()
        assert len(locks) == 1
    finally:
        db.close()


def test_crash_recovery_requeues_running_tasks(client):
    created = client.post(
        "/api/agents/tasks",
        json={"agent_type": "research", "title": "Recover", "instructions": "Continue after crash"},
    ).json()
    db = SessionLocal()
    try:
        task = db.get(AgentTask, created["id"])
        task.status = "running"
        task.current_step = 1
        db.commit()
        recovered = recover_interrupted(db)
        assert recovered == 1
        db.refresh(task)
        assert task.status == "queued"
        assert task.interrupted is True
        finished = run_task(db, task)
        assert finished.status == "completed"
        assert db.query(AgentTaskCheckpoint).filter(AgentTaskCheckpoint.task_id == task.id).count() >= 1
    finally:
        db.close()


def test_workspace_boundary_still_blocks_escape(client):
    from app.services.agents import tool_read_workspace

    try:
        tool_read_workspace("../etc/passwd")
        escaped = True
    except PermissionError:
        escaped = False
    assert escaped is False
