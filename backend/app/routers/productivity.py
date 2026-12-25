import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.auth import require_auth
from app.database import get_db
from app.models import DailyPlan, KnowledgeEntry, Note, Project, Reminder, Todo, utcnow
from app.schemas import (
    DailyPlanIn,
    DailyPlanOut,
    KnowledgeIn,
    KnowledgeOut,
    NoteIn,
    NoteOut,
    ProjectIn,
    ProjectOut,
    ReminderIn,
    ReminderOut,
    TodoIn,
    TodoOut,
)


router = APIRouter(prefix="/api/productivity", tags=["productivity"], dependencies=[Depends(require_auth)])


def _get_or_404(db: Session, model, item_id: int):
    item = db.get(model, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return item


def _plan_out(plan: DailyPlan) -> DailyPlanOut:
    return DailyPlanOut(
        id=plan.id,
        plan_date=plan.plan_date,
        focus=plan.focus,
        items=json.loads(plan.items_json or "[]"),
        notes=plan.notes,
        created_at=plan.created_at,
        updated_at=plan.updated_at,
    )


@router.get("/todos", response_model=list[TodoOut])
def list_todos(db: Session = Depends(get_db)) -> list[Todo]:
    return db.query(Todo).order_by(Todo.id.desc()).all()


@router.post("/todos", response_model=TodoOut)
def create_todo(payload: TodoIn, db: Session = Depends(get_db)) -> Todo:
    item = Todo(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/todos/{item_id}", response_model=TodoOut)
def update_todo(item_id: int, payload: TodoIn, db: Session = Depends(get_db)) -> Todo:
    item = _get_or_404(db, Todo, item_id)
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/todos/{item_id}")
def delete_todo(item_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    db.delete(_get_or_404(db, Todo, item_id))
    db.commit()
    return {"ok": True}


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db)) -> list[Project]:
    return db.query(Project).order_by(Project.id.desc()).all()


@router.post("/projects", response_model=ProjectOut)
def create_project(payload: ProjectIn, db: Session = Depends(get_db)) -> Project:
    item = Project(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/projects/{item_id}", response_model=ProjectOut)
def update_project(item_id: int, payload: ProjectIn, db: Session = Depends(get_db)) -> Project:
    item = _get_or_404(db, Project, item_id)
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/projects/{item_id}")
def delete_project(item_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    db.delete(_get_or_404(db, Project, item_id))
    db.commit()
    return {"ok": True}


@router.get("/notes", response_model=list[NoteOut])
def list_notes(q: str | None = Query(default=None), db: Session = Depends(get_db)) -> list[Note]:
    query = db.query(Note)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Note.title.ilike(like), Note.content.ilike(like), Note.tags.ilike(like)))
    return query.order_by(Note.updated_at.desc()).all()


@router.post("/notes", response_model=NoteOut)
def create_note(payload: NoteIn, db: Session = Depends(get_db)) -> Note:
    item = Note(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/notes/{item_id}", response_model=NoteOut)
def update_note(item_id: int, payload: NoteIn, db: Session = Depends(get_db)) -> Note:
    item = _get_or_404(db, Note, item_id)
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    item.updated_at = utcnow()
    db.commit()
    db.refresh(item)
    return item


@router.delete("/notes/{item_id}")
def delete_note(item_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    db.delete(_get_or_404(db, Note, item_id))
    db.commit()
    return {"ok": True}


@router.get("/plans", response_model=list[DailyPlanOut])
def list_plans(db: Session = Depends(get_db)) -> list[DailyPlanOut]:
    return [_plan_out(item) for item in db.query(DailyPlan).order_by(DailyPlan.plan_date.desc()).all()]


@router.post("/plans", response_model=DailyPlanOut)
def upsert_plan(payload: DailyPlanIn, db: Session = Depends(get_db)) -> DailyPlanOut:
    plan = db.query(DailyPlan).filter(DailyPlan.plan_date == payload.plan_date).first()
    if plan is None:
        plan = DailyPlan(plan_date=payload.plan_date)
        db.add(plan)
    plan.focus = payload.focus
    plan.items_json = json.dumps(payload.items)
    plan.notes = payload.notes
    plan.updated_at = utcnow()
    db.commit()
    db.refresh(plan)
    return _plan_out(plan)


@router.delete("/plans/{item_id}")
def delete_plan(item_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    db.delete(_get_or_404(db, DailyPlan, item_id))
    db.commit()
    return {"ok": True}


@router.get("/reminders", response_model=list[ReminderOut])
def list_reminders(db: Session = Depends(get_db)) -> list[Reminder]:
    return db.query(Reminder).order_by(Reminder.remind_at.asc()).all()


@router.post("/reminders", response_model=ReminderOut)
def create_reminder(payload: ReminderIn, db: Session = Depends(get_db)) -> Reminder:
    item = Reminder(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/reminders/{item_id}", response_model=ReminderOut)
def update_reminder(item_id: int, payload: ReminderIn, db: Session = Depends(get_db)) -> Reminder:
    item = _get_or_404(db, Reminder, item_id)
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/reminders/{item_id}")
def delete_reminder(item_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    db.delete(_get_or_404(db, Reminder, item_id))
    db.commit()
    return {"ok": True}


@router.get("/knowledge", response_model=list[KnowledgeOut])
def list_knowledge(q: str | None = Query(default=None), db: Session = Depends(get_db)) -> list[KnowledgeEntry]:
    query = db.query(KnowledgeEntry)
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                KnowledgeEntry.title.ilike(like),
                KnowledgeEntry.content.ilike(like),
                KnowledgeEntry.tags.ilike(like),
            )
        )
    return query.order_by(KnowledgeEntry.updated_at.desc()).all()


@router.post("/knowledge", response_model=KnowledgeOut)
def create_knowledge(payload: KnowledgeIn, db: Session = Depends(get_db)) -> KnowledgeEntry:
    item = KnowledgeEntry(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/knowledge/{item_id}", response_model=KnowledgeOut)
def update_knowledge(item_id: int, payload: KnowledgeIn, db: Session = Depends(get_db)) -> KnowledgeEntry:
    item = _get_or_404(db, KnowledgeEntry, item_id)
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    item.updated_at = utcnow()
    db.commit()
    db.refresh(item)
    return item


@router.delete("/knowledge/{item_id}")
def delete_knowledge(item_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    db.delete(_get_or_404(db, KnowledgeEntry, item_id))
    db.commit()
    return {"ok": True}
