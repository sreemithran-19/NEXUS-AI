"""Pydantic schemas for inspectable long-term memory."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


MemoryCategory = Literal[
    "profile",
    "preference",
    "project_fact",
    "decision",
    "learning_note",
    "workflow",
    "general",
]
MemoryStatus = Literal["confirmed", "tentative", "archived"]


class MemoryCreate(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    content: str = Field(min_length=1, max_length=12000)
    category: MemoryCategory = "general"
    status: MemoryStatus = "tentative"
    confidence: float = Field(default=0.75, ge=0.0, le=1.0)
    project_key: str | None = Field(default=None, max_length=100)

    @field_validator("title", "content")
    @classmethod
    def values_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Memory title and content cannot be blank.")
        return value

    @field_validator("project_key")
    @classmethod
    def normalize_project_key(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class MemoryUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=180)
    content: str | None = Field(default=None, min_length=1, max_length=12000)
    category: MemoryCategory | None = None
    status: MemoryStatus | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    project_key: str | None = Field(default=None, max_length=100)

    @field_validator("title", "content")
    @classmethod
    def updated_values_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Memory title and content cannot be blank.")
        return value

    @field_validator("project_key")
    @classmethod
    def normalize_project_key(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def reject_null_required_patch_fields(self):
        for field_name in ("title", "content", "category", "status", "confidence"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null.")
        return self


class MemoryFromMessageCreate(BaseModel):
    title: str | None = Field(default=None, max_length=180)
    category: MemoryCategory = "general"
    status: MemoryStatus = "tentative"
    confidence: float = Field(default=0.75, ge=0.0, le=1.0)
    project_key: str | None = Field(default=None, max_length=100)


class MemoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    content: str
    category: MemoryCategory
    status: MemoryStatus
    confidence: float
    project_key: str | None
    source_type: Literal["manual", "conversation"]
    source_label: str | None
    source_conversation_id: UUID | None
    source_message_id: UUID | None
    created_at: datetime
    updated_at: datetime


class MemoryReindexRead(BaseModel):
    attempted: int
    embedded: int
    remaining: int
