"""Anthropic Claude implementation of the NEXUS model provider contract."""

from typing import Any, Sequence

from anthropic import AsyncAnthropic

from app.core.config import Settings, get_settings
from app.providers.base import (
    ChatInput,
    ModelReply,
    ProviderConfigurationError,
    ProviderError,
)


class ClaudeProvider:
    """Call Claude's Messages API through Anthropic's official async SDK."""

    def __init__(self, client: Any | None = None, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        if client is not None:
            self.client = client
        elif self.settings.anthropic_api_key:
            self.client = AsyncAnthropic(
                api_key=self.settings.anthropic_api_key,
                timeout=self.settings.anthropic_timeout_seconds,
            )
        else:
            self.client = None

    async def generate(self, messages: Sequence[ChatInput]) -> ModelReply:
        if not self.settings.anthropic_api_key:
            raise ProviderConfigurationError(
                "Claude is not configured. Add ANTHROPIC_API_KEY to backend/.env."
            )

        model = self.settings.anthropic_model.strip()
        if not model:
            raise ProviderConfigurationError(
                "No Claude model is selected. Set ANTHROPIC_MODEL in backend/.env."
            )
        if self.client is None:
            raise ProviderConfigurationError("The Claude client could not be initialized.")

        system_parts = [
            item.content for item in messages if item.role in {"system", "developer"}
        ]
        conversation = [
            {"role": item.role, "content": item.content}
            for item in messages
            if item.role in {"user", "assistant"}
        ]
        if not conversation:
            raise ProviderError("The Claude request has no supported conversation messages.")

        kwargs: dict[str, Any] = {
            "model": model,
            "max_tokens": self.settings.anthropic_max_tokens,
            "messages": conversation,
        }
        if system_parts:
            kwargs["system"] = "\n\n".join(system_parts)

        try:
            response = await self.client.messages.create(**kwargs)
        except Exception as exc:
            raise ProviderError(
                "The Claude request failed. Check provider settings, usage limits, and connectivity."
            ) from exc

        text_parts = [
            block.text
            for block in getattr(response, "content", [])
            if getattr(block, "type", None) == "text" and getattr(block, "text", None)
        ]
        answer = "\n".join(text_parts).strip()
        if not answer:
            raise ProviderError("Claude returned no text response.")

        usage = getattr(response, "usage", None)
        return ModelReply(
            text=answer,
            model=getattr(response, "model", None) or model,
            input_tokens=getattr(usage, "input_tokens", None),
            output_tokens=getattr(usage, "output_tokens", None),
        )
