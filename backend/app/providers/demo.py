"""Clearly labeled local demonstration engine.

Demo Mode never calls an external model. It can still exercise local tools,
memory, personality, business data, productivity data, and the agent queue.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import AsyncIterator

from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Memory, Personality, Todo
from app.services.agents import enqueue_task
from app.services.business import financial_summary
from app.services.memory import retrieve_relevant_memories


DEMO_BANNER = (
    "**Demo Mode** — This reply is simulated locally. "
    "It is not output from a real AI model and no paid API was used."
)


def _personality(db: Session) -> Personality:
    row = db.query(Personality).first()
    return row or Personality()


def _apply_local_actions(db: Session, message: str) -> list[str]:
    notes: list[str] = []
    text = message.strip()
    lower = text.lower()

    remember = re.match(r"^(?:/remember|remember(?: that)?|save memory[:]?)\s+(.+)$", text, re.I | re.S)
    if remember:
        content = remember.group(1).strip()
        db.add(Memory(content=content, source="demo", tags="demo"))
        db.commit()
        notes.append(f"Saved a local memory: {content}")

    todo = re.match(r"^(?:/todo|add todo[:]?|create todo[:]?)\s+(.+)$", text, re.I | re.S)
    if todo:
        title = todo.group(1).strip()
        db.add(Todo(title=title))
        db.commit()
        notes.append(f"Created a to-do: {title}")

    income = re.match(r"^(?:/income|add income)\s+([0-9]+(?:\.[0-9]+)?)\s*(.*)$", text, re.I)
    if income:
        from app.models import Transaction

        amount = float(income.group(1))
        description = income.group(2).strip() or "Demo income"
        db.add(Transaction(kind="income", amount=amount, category="demo", description=description))
        db.commit()
        notes.append(f"Recorded demo income of {amount:.2f}.")

    expense = re.match(r"^(?:/expense|add expense)\s+([0-9]+(?:\.[0-9]+)?)\s*(.*)$", text, re.I)
    if expense:
        from app.models import Transaction

        amount = float(expense.group(1))
        description = expense.group(2).strip() or "Demo expense"
        db.add(Transaction(kind="expense", amount=amount, category="demo", description=description))
        db.commit()
        notes.append(f"Recorded demo expense of {amount:.2f}.")

    agent = re.match(
        r"^(?:/agent|queue agent|run agent)\s+(research|coding|planning|business_analysis|task_execution)\s*[:\-]?\s*(.+)$",
        text,
        re.I | re.S,
    )
    if agent:
        agent_type = agent.group(1).lower()
        instructions = agent.group(2).strip()
        task = enqueue_task(
            db,
            agent_type=agent_type,
            title=f"Demo {agent_type} task",
            instructions=instructions,
            sensitive=False,
            destructive=False,
        )
        notes.append(f"Queued {agent_type} agent task #{task.id} for human review or local demo execution.")

    if lower in {"/summary", "financial summary", "show summary"} or "financial summary" in lower:
        summary = financial_summary(db)
        notes.append(
            "Local financial summary: "
            f"income {summary['income']:.2f}, expenses {summary['expenses']:.2f}, net {summary['net']:.2f}."
        )

    if lower in {"/help", "help"}:
        notes.append(
            "Demo commands: /remember, /todo, /income, /expense, /summary, /agent <type> <task>, /help."
        )

    return notes


def build_demo_reply(db: Session, message: str, attachment_names: list[str] | None = None) -> str:
    personality = _personality(db)
    actions = _apply_local_actions(db, message)
    memories = []
    if personality.memory_enabled:
        memories = retrieve_relevant_memories(db, message, personality.memory_max_inject)

    style = personality.communication_style
    name = personality.assistant_name
    length = personality.response_length
    language = personality.preferred_language

    lines = [
        DEMO_BANNER,
        "",
        f"Hello, I am {name} running in demonstration mode.",
        f"Style: {style}. Personality: {personality.personality}. Language: {language}.",
        "",
        f"You said: {message.strip()}",
    ]

    if attachment_names:
        lines.append("Attachments received: " + ", ".join(attachment_names))

    if memories:
        lines.append("")
        lines.append("Relevant local memories:")
        for memory in memories:
            lines.append(f"- {memory.content}")

    if actions:
        lines.append("")
        lines.append("Local actions completed:")
        for action in actions:
            lines.append(f"- {action}")

    lines.append("")
    if length == "short":
        lines.append("This is a short simulated reply so you can test the chat UI, storage, and tools.")
    elif length == "long":
        lines.append(
            "This longer simulated reply walks through the same path a real provider would use: "
            "your message is stored, personality settings are applied, memories are retrieved, "
            "and optional local tools can update todos, finances, or the agent queue. "
            "Connect an official API key in Settings when you want a real model response."
        )
    else:
        lines.append(
            "I stored this turn locally and can use your saved memories, personality, "
            "business tools, productivity tools, and agent queue. "
            "Add an official API key when you want a real model."
        )

    lines.append("")
    lines.append("```text")
    lines.append("demo-mode: true")
    lines.append("provider: demo")
    lines.append("model: luna-demo")
    lines.append("```")
    return "\n".join(lines)


async def stream_demo_reply(
    db: Session,
    message: str,
    settings: Settings,
    attachment_names: list[str] | None = None,
) -> AsyncIterator[str]:
    reply = build_demo_reply(db, message, attachment_names)
    delay = max(settings.stream_delay_ms, 0) / 1000
    tokens = re.findall(r"\S+\s*", reply)
    if not tokens:
        tokens = [reply]
    for token in tokens:
        yield token
        if delay:
            await asyncio.sleep(delay)
