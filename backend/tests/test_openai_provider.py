"""Mock-based tests for the OpenAI provider adapter."""

from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.providers.base import ChatInput, ProviderConfigurationError
from app.providers.openai_provider import OpenAIProvider


class FakeResponses:
    def __init__(self) -> None:
        self.kwargs = None

    async def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(
            output_text="NEXUS test reply",
            model="mock-model",
            usage=SimpleNamespace(input_tokens=7, output_tokens=4),
        )


class FakeClient:
    def __init__(self) -> None:
        self.responses = FakeResponses()


@pytest.mark.asyncio
async def test_openai_provider_uses_responses_api_and_returns_usage() -> None:
    client = FakeClient()
    settings = Settings(openai_api_key="test-key", openai_model="mock-model")
    provider = OpenAIProvider(client=client, settings=settings)

    result = await provider.generate([ChatInput(role="user", content="Hello")])

    assert result.text == "NEXUS test reply"
    assert result.model == "mock-model"
    assert result.input_tokens == 7
    assert result.output_tokens == 4
    assert client.responses.kwargs["model"] == "mock-model"
    assert client.responses.kwargs["input"] == [{"role": "user", "content": "Hello"}]


@pytest.mark.asyncio
async def test_openai_provider_requires_api_key() -> None:
    provider = OpenAIProvider(
        client=FakeClient(),
        settings=Settings(openai_api_key="", openai_model="mock-model"),
    )

    with pytest.raises(ProviderConfigurationError):
        await provider.generate([ChatInput(role="user", content="Hello")])


@pytest.mark.asyncio
async def test_openai_provider_requires_explicit_model() -> None:
    provider = OpenAIProvider(
        client=FakeClient(),
        settings=Settings(openai_api_key="test-key", openai_model=""),
    )

    with pytest.raises(ProviderConfigurationError):
        await provider.generate([ChatInput(role="user", content="Hello")])
