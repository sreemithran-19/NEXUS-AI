"""Perplexity Agent API provider with web-search citations."""

from typing import Any, Sequence

import httpx

from app.core.config import Settings, get_settings
from app.providers.base import (
    ChatInput,
    ModelReply,
    ProviderConfigurationError,
    ProviderError,
)


class PerplexityProvider:
    """Use Perplexity's current Agent API for web-grounded responses."""

    ENDPOINT = "https://api.perplexity.ai/v1/agent"

    def __init__(self, client: Any | None = None, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.client = client

    @staticmethod
    def _extract_text(payload: dict[str, Any]) -> str:
        direct_text = payload.get("output_text")
        if isinstance(direct_text, str) and direct_text.strip():
            return direct_text.strip()

        parts: list[str] = []
        for item in payload.get("output", []):
            if not isinstance(item, dict) or item.get("type") != "message":
                continue
            for block in item.get("content", []):
                if isinstance(block, dict) and block.get("type") == "output_text":
                    value = block.get("text")
                    if isinstance(value, str) and value.strip():
                        parts.append(value.strip())
        return "\n".join(parts).strip()

    @staticmethod
    def _extract_citations(payload: dict[str, Any]) -> list[dict[str, str]]:
        citations: list[dict[str, str]] = []
        seen: set[str] = set()
        for item in payload.get("output", []):
            if not isinstance(item, dict) or item.get("type") != "search_results":
                continue
            for result in item.get("results", []):
                if not isinstance(result, dict):
                    continue
                url = result.get("url")
                if not isinstance(url, str) or not url.startswith(("https://", "http://")):
                    continue
                if url in seen:
                    continue
                seen.add(url)
                citation = {"url": url}
                for key in ("title", "snippet", "date"):
                    value = result.get(key)
                    if isinstance(value, str) and value:
                        citation[key] = value[:1000]
                citations.append(citation)
        return citations[:12]

    async def generate(self, messages: Sequence[ChatInput]) -> ModelReply:
        if not self.settings.perplexity_api_key:
            raise ProviderConfigurationError(
                "Perplexity is not configured. Add PERPLEXITY_API_KEY to backend/.env."
            )

        supported_messages = [
            {"role": item.role, "content": item.content}
            for item in messages
            if item.role in {"system", "developer", "user", "assistant"}
        ]
        if not supported_messages:
            raise ProviderError("The Perplexity request has no supported messages.")

        payload = {
            "input": supported_messages,
            "effort": self.settings.perplexity_effort,
            "max_output_tokens": self.settings.perplexity_max_output_tokens,
            "tools": [{"type": "web_search"}],
        }
        headers = {
            "Authorization": f"Bearer {self.settings.perplexity_api_key}",
            "Content-Type": "application/json",
        }

        try:
            if self.client is not None:
                response = await self.client.post(
                    self.ENDPOINT,
                    json=payload,
                    headers=headers,
                    timeout=self.settings.perplexity_timeout_seconds,
                )
                response.raise_for_status()
                data = response.json()
            else:
                async with httpx.AsyncClient(
                    timeout=self.settings.perplexity_timeout_seconds
                ) as client:
                    response = await client.post(self.ENDPOINT, json=payload, headers=headers)
                    response.raise_for_status()
                    data = response.json()
        except Exception as exc:
            raise ProviderError(
                "The Perplexity request failed. Check the API key, usage limits, and connectivity."
            ) from exc

        if not isinstance(data, dict):
            raise ProviderError("Perplexity returned an unreadable response.")
        if data.get("status") in {"failed", "cancelled", "incomplete"}:
            raise ProviderError("Perplexity did not complete the research request.")

        answer = self._extract_text(data)
        if not answer:
            raise ProviderError("Perplexity returned no text response.")

        usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
        model = data.get("model")
        return ModelReply(
            text=answer,
            model=model if isinstance(model, str) else "perplexity-agent",
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
            citations=self._extract_citations(data),
        )
