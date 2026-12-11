"""Mock-based tests for Perplexity's Agent API adapter."""

import pytest

from app.core.config import Settings
from app.providers.base import ChatInput, ProviderConfigurationError
from app.providers.perplexity_provider import PerplexityProvider


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self.payload


class FakeHttpClient:
    def __init__(self, payload: dict) -> None:
        self.payload = payload
        self.kwargs = None

    async def post(self, url: str, **kwargs):
        self.kwargs = {"url": url, **kwargs}
        return FakeResponse(self.payload)


@pytest.mark.asyncio
async def test_perplexity_agent_api_returns_text_and_citations() -> None:
    client = FakeHttpClient(
        {
            "status": "completed",
            "model": "perplexity-test-model",
            "output": [
                {
                    "type": "search_results",
                    "results": [
                        {
                            "title": "Official source",
                            "url": "https://example.com/docs",
                            "snippet": "Verified reference",
                            "date": "2026-12-10",
                        }
                    ],
                },
                {
                    "type": "message",
                    "content": [
                        {"type": "output_text", "text": "A web-grounded answer."}
                    ],
                },
            ],
            "usage": {"input_tokens": 10, "output_tokens": 20},
        }
    )
    settings = Settings(perplexity_api_key="test-key", perplexity_effort="fast")
    provider = PerplexityProvider(client=client, settings=settings)

    result = await provider.generate([ChatInput(role="user", content="Research this")])

    assert result.text == "A web-grounded answer."
    assert result.model == "perplexity-test-model"
    assert result.input_tokens == 10
    assert result.output_tokens == 20
    assert result.citations[0]["url"] == "https://example.com/docs"
    assert client.kwargs["url"] == PerplexityProvider.ENDPOINT
    assert client.kwargs["json"]["tools"] == [{"type": "web_search"}]
    assert client.kwargs["json"]["effort"] == "fast"


@pytest.mark.asyncio
async def test_perplexity_provider_requires_api_key() -> None:
    provider = PerplexityProvider(
        client=FakeHttpClient({}),
        settings=Settings(perplexity_api_key=""),
    )
    with pytest.raises(ProviderConfigurationError):
        await provider.generate([ChatInput(role="user", content="Search")])
