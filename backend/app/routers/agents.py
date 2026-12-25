from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.auth import require_auth
from app.database import get_db
from app.models import AgentLog, AgentPermission, AgentTask
from app.schemas import (
    AgentLogOut,
    AgentPermissionOut,
    AgentPermissionUpdate,
    AgentTaskCreate,
    AgentTaskOut,
    ApprovalDecision,
)
from app.database import SessionLocal
from app.models import AgentStep
from app.services.agents import approve_task, enqueue_task, recover_interrupted, run_task, run_tasks_parallel


router = APIRouter(prefix="/api/agents", tags=["agents"], dependencies=[Depends(require_auth)])


@router.get("/permissions", response_model=list[AgentPermissionOut])
def list_permissions(db: Session = Depends(get_db)) -> list[AgentPermission]:
    return db.query(AgentPermission).order_by(AgentPermission.agent_type.asc()).all()


@router.patch("/permissions/{agent_type}", response_model=AgentPermissionOut)
def update_permissions(
    agent_type: str, payload: AgentPermissionUpdate, db: Session = Depends(get_db)
) -> AgentPermission:
    row = db.query(AgentPermission).filter(AgentPermission.agent_type == agent_type).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Unknown agent type")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


@router.get("/tasks", response_model=list[AgentTaskOut])
def list_tasks(db: Session = Depends(get_db)) -> list[AgentTask]:
    return db.query(AgentTask).order_by(AgentTask.id.desc()).all()


@router.post("/tasks", response_model=AgentTaskOut)
def create_task(payload: AgentTaskCreate, db: Session = Depends(get_db)) -> AgentTask:
    return enqueue_task(
        db,
        agent_type=payload.agent_type,
        title=payload.title,
        instructions=payload.instructions,
        sensitive=payload.sensitive,
        destructive=payload.destructive,
        max_steps=payload.max_steps,
    )


@router.get("/tasks/{task_id}", response_model=AgentTaskOut)
def get_task(task_id: int, db: Session = Depends(get_db)) -> AgentTask:
    task = db.get(AgentTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/tasks/{task_id}/logs", response_model=list[AgentLogOut])
def get_logs(task_id: int, db: Session = Depends(get_db)) -> list[AgentLog]:
    task = (
        db.query(AgentTask)
        .options(joinedload(AgentTask.logs))
        .filter(AgentTask.id == task_id)
        .first()
    )
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task.logs


@router.post("/tasks/{task_id}/approve", response_model=AgentTaskOut)
def decide_task(task_id: int, payload: ApprovalDecision, db: Session = Depends(get_db)) -> AgentTask:
    task = db.get(AgentTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return approve_task(db, task, payload.approved, payload.note)


@router.get("/tasks/{task_id}/steps")
def get_steps(task_id: int, db: Session = Depends(get_db)) -> list[dict]:
    task = db.get(AgentTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    steps = db.query(AgentStep).filter(AgentStep.task_id == task_id).order_by(AgentStep.step_index.asc()).all()
    return [
        {
            "id": step.id,
            "step_index": step.step_index,
            "tool_name": step.tool_name,
            "status": step.status,
            "output_text": step.output_text,
        }
        for step in steps
    ]


@router.post("/tasks/{task_id}/run", response_model=AgentTaskOut)
def execute_task(task_id: int, db: Session = Depends(get_db)) -> AgentTask:
    task = db.get(AgentTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return run_task(db, task)


@router.post("/run-parallel")
def run_parallel(payload: dict, db: Session = Depends(get_db)) -> dict:
    task_ids = payload.get("task_ids") or []
    if not isinstance(task_ids, list) or not task_ids:
        raise HTTPException(status_code=400, detail="task_ids is required")
    completed = run_tasks_parallel(SessionLocal, [int(item) for item in task_ids])
    return {"completed_ids": completed}


@router.post("/recover")
def recover(db: Session = Depends(get_db)) -> dict[str, int]:
    return {"recovered": recover_interrupted(db)}


@router.post("/tasks/{task_id}/cancel", response_model=AgentTaskOut)
def cancel_task(task_id: int, db: Session = Depends(get_db)) -> AgentTask:
    task = db.get(AgentTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status in {"completed", "rejected"}:
        raise HTTPException(status_code=400, detail="Task can no longer be cancelled")
    task.status = "cancelled"
    db.commit()
    db.refresh(task)
    return task
