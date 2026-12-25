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
from app.services.agents import approve_task, enqueue_task, run_task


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


@router.post("/tasks/{task_id}/run", response_model=AgentTaskOut)
def execute_task(task_id: int, db: Session = Depends(get_db)) -> AgentTask:
    task = db.get(AgentTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return run_task(db, task)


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
