"""Pydantic request and response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    demo_mode: bool
    auth_required: bool


class ConversationCreate(BaseModel):
    title: str = "New conversation"
    provider: str = "demo"
    model: str = "luna-demo"
    folder_id: int | None = None


class ConversationUpdate(BaseModel):
    title: str | None = None
    provider: str | None = None
    model: str | None = None
    folder_id: int | None = None


class MessageOut(ORMModel):
    id: int
    conversation_id: int
    role: str
    content: str
    provider: str | None
    model: str | None
    is_demo: bool
    attachments_json: str
    created_at: datetime
    edited_at: datetime | None


class ConversationOut(ORMModel):
    id: int
    title: str
    provider: str
    model: str
    folder_id: int | None = None
    summary: str = ""
    created_at: datetime
    updated_at: datetime
    messages: list[MessageOut] = []


class ConversationSummary(ORMModel):
    id: int
    title: str
    provider: str
    model: str
    folder_id: int | None = None
    created_at: datetime
    updated_at: datetime


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=32000)
    conversation_id: int | None = None
    provider: str | None = None
    model: str | None = None
    attachment_ids: list[int] = Field(default_factory=list)
    edit_message_id: int | None = None
    regenerate: bool = False


class MessageEdit(BaseModel):
    content: str = Field(min_length=1, max_length=32000)


class MemoryCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    tags: str = ""
    source: str = "user"
    category: str | None = None
    enabled: bool = True


class MemoryUpdate(BaseModel):
    content: str | None = Field(default=None, min_length=1, max_length=4000)
    tags: str | None = None
    enabled: bool | None = None


class MemoryOut(ORMModel):
    id: int
    content: str
    tags: str
    source: str
    category: str = "general"
    enabled: bool
    created_at: datetime
    updated_at: datetime


class PersonalityUpdate(BaseModel):
    assistant_name: str | None = Field(default=None, min_length=1, max_length=80)
    communication_style: str | None = None
    response_length: str | None = None
    personality: str | None = None
    system_instructions: str | None = Field(default=None, max_length=8000)
    preferred_language: str | None = None
    default_provider: str | None = None
    default_model: str | None = None
    memory_enabled: bool | None = None
    memory_auto_save: bool | None = None
    memory_max_inject: int | None = Field(default=None, ge=0, le=20)
    fallback_providers: str | None = None
    context_token_limit: int | None = Field(default=None, ge=500, le=32000)
    memory_retention_days: int | None = Field(default=None, ge=0, le=3650)
    currency: str | None = None
    base_currency: str | None = None
    fx_mode: str | None = None
    usd_to_xcd_peg: float | None = Field(default=None, gt=0)
    usd_to_xcd_buy: float | None = Field(default=None, gt=0)
    usd_to_xcd_sell: float | None = Field(default=None, gt=0)
    daily_spend_limit_usd: float | None = Field(default=None, ge=0)
    monthly_spend_limit_usd: float | None = Field(default=None, ge=0)
    agent_max_steps: int | None = Field(default=None, ge=1, le=20)
    agent_timeout_seconds: int | None = Field(default=None, ge=5, le=3600)
    agent_max_concurrent: int | None = Field(default=None, ge=1, le=8)


class PersonalityOut(ORMModel):
    id: int
    assistant_name: str
    communication_style: str
    response_length: str
    personality: str
    system_instructions: str
    preferred_language: str
    default_provider: str
    default_model: str
    memory_enabled: bool
    memory_auto_save: bool
    memory_max_inject: int
    fallback_providers: str = "demo"
    context_token_limit: int = 6000
    memory_retention_days: int = 0
    currency: str = "XCD"
    base_currency: str = "XCD"
    fx_mode: str = "FIXED_PEG"
    usd_to_xcd_peg: float = 2.70
    usd_to_xcd_buy: float = 2.67
    usd_to_xcd_sell: float = 2.7169
    daily_spend_limit_usd: float = 0.0
    monthly_spend_limit_usd: float = 0.0
    agent_max_steps: int = 8
    agent_timeout_seconds: int = 120
    agent_max_concurrent: int = 2


class ProviderUpdate(BaseModel):
    api_key: str | None = None
    base_url: str | None = None
    default_model: str | None = None
    enabled: bool | None = None
    clear_api_key: bool = False


class ProviderOut(BaseModel):
    provider: str
    display_name: str
    enabled: bool
    configured: bool
    api_key_masked: str | None
    base_url: str | None
    default_model: str | None
    models: list[str]
    official_docs: str


class AttachmentOut(ORMModel):
    id: int
    original_name: str
    content_type: str
    size_bytes: int
    extension: str
    created_at: datetime


class TransactionIn(BaseModel):
    kind: Literal["income", "expense"]
    amount: float = Field(gt=0)
    category: str = "general"
    description: str = ""
    occurred_on: str = ""


class TransactionOut(TransactionIn, ORMModel):
    id: int
    created_at: datetime


class DebtIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    amount: float = Field(gt=0)
    direction: Literal["owed_by_me", "owed_to_me"] = "owed_by_me"
    due_date: str | None = None
    status: Literal["open", "paid", "overdue"] = "open"
    notes: str = ""


class DebtOut(DebtIn, ORMModel):
    id: int
    created_at: datetime


class CustomerIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = ""
    phone: str = ""
    balance: float = 0.0
    notes: str = ""


class CustomerOut(CustomerIn, ORMModel):
    id: int
    created_at: datetime


class InventoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    sku: str = ""
    quantity: float = Field(default=0.0, ge=0)
    unit_cost: float = Field(default=0.0, ge=0)
    unit_price: float = Field(default=0.0, ge=0)
    reorder_level: float = Field(default=0.0, ge=0)


class InventoryOut(InventoryIn, ORMModel):
    id: int
    created_at: datetime


class BusinessTaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    status: Literal["open", "in_progress", "done"] = "open"
    priority: Literal["low", "medium", "high"] = "medium"
    due_date: str | None = None
    notes: str = ""


class BusinessTaskOut(BusinessTaskIn, ORMModel):
    id: int
    created_at: datetime


class BusinessNoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = ""


class BusinessNoteOut(BusinessNoteIn, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime


class FinancialSummary(BaseModel):
    income: float
    expenses: float
    net: float
    open_debts_owed_by_me: float
    open_debts_owed_to_me: float
    customer_receivables: float
    inventory_value: float
    low_stock_count: int
    sales_total: float = 0.0


class TodoIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    done: bool = False
    priority: Literal["low", "medium", "high"] = "medium"
    due_date: str | None = None
    project_id: int | None = None


class TodoOut(TodoIn, ORMModel):
    id: int
    created_at: datetime


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str = ""
    status: Literal["active", "paused", "done"] = "active"


class ProjectOut(ProjectIn, ORMModel):
    id: int
    created_at: datetime


class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = ""
    tags: str = ""


class NoteOut(NoteIn, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime


class DailyPlanIn(BaseModel):
    plan_date: str
    focus: str = ""
    items: list[str] = Field(default_factory=list)
    notes: str = ""


class DailyPlanOut(ORMModel):
    id: int
    plan_date: str
    focus: str
    items: list[str]
    notes: str
    created_at: datetime
    updated_at: datetime


class ReminderIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    remind_at: str
    done: bool = False
    notes: str = ""


class ReminderOut(ReminderIn, ORMModel):
    id: int
    created_at: datetime


class KnowledgeIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = ""
    tags: str = ""


class KnowledgeOut(KnowledgeIn, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime


class AgentPermissionUpdate(BaseModel):
    can_read: bool | None = None
    can_write: bool | None = None
    can_delete: bool | None = None
    can_network: bool | None = None
    can_execute: bool | None = None
    require_approval_for_sensitive: bool | None = None


class AgentPermissionOut(ORMModel):
    id: int
    agent_type: str
    can_read: bool
    can_write: bool
    can_delete: bool
    can_network: bool
    can_execute: bool
    require_approval_for_sensitive: bool


class AgentTaskCreate(BaseModel):
    agent_type: Literal[
        "research",
        "coding",
        "planning",
        "business_analysis",
        "task_execution",
        "data_analysis",
        "debugging",
        "quality_assurance",
    ]
    title: str = Field(min_length=1, max_length=200)
    instructions: str = Field(min_length=1, max_length=8000)
    sensitive: bool = False
    destructive: bool = False
    max_steps: int = Field(default=8, ge=1, le=20)
    timeout_seconds: int = Field(default=120, ge=5, le=3600)
    workspace_path: str = ""


class AgentTaskOut(ORMModel):
    id: int
    agent_type: str
    title: str
    instructions: str
    status: str
    progress: int
    result: str
    sensitive: bool
    requires_approval: bool
    approved: bool
    max_steps: int = 8
    current_step: int = 0
    interrupted: bool = False
    timeout_seconds: int = 120
    pause_requested: bool = False
    created_at: datetime
    updated_at: datetime


class AgentLogOut(ORMModel):
    id: int
    task_id: int
    level: str
    message: str
    created_at: datetime


class ApprovalDecision(BaseModel):
    approved: bool
    note: str = ""


class SearchQuery(BaseModel):
    q: str = Field(min_length=1, max_length=200)


class ExportFormat(BaseModel):
    format: Literal["markdown", "json"] = "markdown"


def csv_safe(value: Any) -> str:
    text = "" if value is None else str(value)
    if text[:1] in {"=", "+", "-", "@"}:
        return f"'{text}"
    return text
