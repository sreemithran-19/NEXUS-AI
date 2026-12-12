"""Request and response schemas for persistent chat."""
from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.schemas.intelligence import IntelligencePlanRead

ProviderName = Literal["openai", "claude", "perplexity"]

class ConversationCreate(BaseModel):
    title: str = Field(default="New conversation", min_length=1, max_length=200)
    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Conversation title cannot be blank.")
        return value

class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=20000)
    provider: ProviderName | None = None
    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message content cannot be blank.")
        return value

class CitationRead(BaseModel):
    url: str
    title: str | None = None
    snippet: str | None = None
    date: str | None = None

class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    citations: list[CitationRead] = Field(default_factory=list)
    created_at: datetime

class ConversationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime

class ConversationDetail(ConversationRead):
    messages: list[MessageRead]

class ProviderStatus(BaseModel):
    id: ProviderName
    name: str
    configured: bool
    default: bool = False

class SendMessageResponse(BaseModel):
    conversation_id: UUID
    user_message: MessageRead
    assistant_message: MessageRead
    provider: ProviderName
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    citations: list[CitationRead] = Field(default_factory=list)
    intelligence_plan: IntelligencePlanRead
    intelligence_run_id: UUID
