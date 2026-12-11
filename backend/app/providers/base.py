"""Provider-independent model request and response types."""

from dataclasses import dataclass, field
from typing import Protocol, Sequence


@dataclass(frozen=True)
class ChatInput:
    role: str
    content: str


@dataclass(frozen=True)
class ModelReply:
    text: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    citations: list[dict[str, str]] = field(default_factory=list)


class ProviderError(Exception):
    """Base exception for model provider failures."""


class ProviderConfigurationError(ProviderError):
    """Raised when provider credentials or model settings are missing."""


class ModelProvider(Protocol):
    async def generate(self, messages: Sequence[ChatInput]) -> ModelReply:
        """Generate one assistant response from an ordered message history."""
