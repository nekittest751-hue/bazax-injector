from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from sqlalchemy import Column
from sqlalchemy.types import JSON
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TaskStatus(str, Enum):
    pending = "pending"
    sent = "sent"
    done = "done"
    failed = "failed"
    timeout = "timeout"


class Agent(SQLModel, table=True):
    __tablename__ = "agents"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    key: str = Field(index=True, unique=True)
    hwid: str = Field(default="", index=True)
    hostname: str = Field(default="")
    username: str = Field(default="")
    os_name: str = Field(default="")
    arch: str = Field(default="")
    ip: str = Field(default="")
    version: str = Field(default="")
    country: str = Field(default="")
    tags: list[str] = Field(default_factory=list, sa_column=Column(JSON, default=list))
    online: bool = Field(default=False)
    first_seen: datetime = Field(default_factory=utcnow)
    last_seen: datetime = Field(default_factory=utcnow)


class AgentEvent(SQLModel, table=True):
    __tablename__ = "agent_events"

    id: int | None = Field(default=None, primary_key=True)
    agent_id: uuid.UUID = Field(index=True, foreign_key="agents.id")
    kind: str = Field(default="info")
    message: str = Field(default="")
    created_at: datetime = Field(default_factory=utcnow)


class AgentTask(SQLModel, table=True):
    __tablename__ = "agent_tasks"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    agent_id: uuid.UUID = Field(index=True, foreign_key="agents.id")
    kind: str = Field(default="shell")
    payload: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON, default=dict))
    status: TaskStatus = Field(default=TaskStatus.pending)
    output: str = Field(default="")
    error: str = Field(default="")
    created_at: datetime = Field(default_factory=utcnow)
    finished_at: datetime | None = Field(default=None)


class StageFile(SQLModel, table=True):
    __tablename__ = "stage_files"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    filename: str = Field(default="")
    size: int = Field(default=0)
    sha256: str = Field(default="", index=True)
    uploaded_by: str = Field(default="panel")
    downloads: int = Field(default=0)
    created_at: datetime = Field(default_factory=utcnow)
