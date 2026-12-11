"""OpenAI implementation of the provider-independent model contract."""

from typing import Any, Sequence

from openai import AsyncOpenAI

from app.core.config import Settings, get_settings
from app.providers.base import (
    ChatInput,
    ModelReply,
    ProviderConfigurationError,
    ProviderError,
)


class OpenAIProvider:
    """Generate text with OpenAI while keeping SDK details out of services."""

    def __init__(self, client: Any | None = None, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        if client is not None:
            self.client = client
        elif self.settings.openai_api_key:
            self.client = AsyncOpenAI(
                api_key=self.settings.openai_api_key,
                timeout=self.settings.openai_timeout_seconds,
            )
        else:
            self.client = None

    async def generate(self, messages: Sequence[ChatInput]) -> ModelReply:
        if not self.settings.openai_api_key:
            raise ProviderConfigurationError(
                "OpenAI is not configured. Add OPENAI_API_KEY to backend/.env."
            )

        model = self.settings.openai_model.strip()
        if not model:
            raise ProviderConfigurationError(
                "No OpenAI model is selected. Set OPENAI_MODEL in backend/.env."
            )
        if self.client is None:
            raise ProviderConfigurationError("The OpenAI client could not be initialized.")

        input_items = [
            {"role": item.role, "content": item.content}
            for item in messages
            if item.role in {"system", "developer", "user", "assistant"}
        ]
        if not input_items:
            raise ProviderError("The model request has no supported messages.")

        try:
            response = await self.client.responses.create(
                model=model,
                input=input_items,
            )
        except Exception as exc:
            raise ProviderError(
                "The OpenAI request failed. Check provider settings, usage limits, and connectivity."
            ) from exc

        text = (getattr(response, "output_text", None) or "").strip()
        if not text:
            raise ProviderError("The model returned no text response.")

        usage = getattr(response, "usage", None)
        return ModelReply(
            text=text,
            model=getattr(response, "model", None) or model,
            input_tokens=getattr(usage, "input_tokens", None),
            output_tokens=getattr(usage, "output_tokens", None),
        )
