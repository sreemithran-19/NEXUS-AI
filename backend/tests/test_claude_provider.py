"""Mock-based tests for the Claude provider adapter."""

from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.providers.base import ChatInput, ProviderConfigurationError
from app.providers.claude_provider import ClaudeProvider


class FakeMessages:
    def __init__(self) -> None:
        self.kwargs = None

    async def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text="Claude mock answer")],
            model="claude-mock",
            usage=SimpleNamespace(input_tokens=8, output_tokens=5),
        )


class FakeClient:
    def __init__(self) -> None:
        self.messages = FakeMessages()


@pytest.mark.asyncio
async def test_claude_provider_maps_system_and_conversation_messages() -> None:
    client = FakeClient()
    settings = Settings(
        anthropic_api_key="test-key",
        anthropic_model="claude-mock",
        anthropic_max_tokens=1000,
    )
    provider = ClaudeProvider(client=client, settings=settings)

    result = await provider.generate(
        [
            ChatInput(role="system", content="You are NEXUS."),
            ChatInput(role="user", content="Hello"),
            ChatInput(role="assistant", content="Hi"),
            ChatInput(role="user", content="How are you?"),
        ]
    )

    assert result.text == "Claude mock answer"
    assert result.model == "claude-mock"
    assert result.input_tokens == 8
    assert result.output_tokens == 5
    assert client.messages.kwargs["system"] == "You are NEXUS."
    assert client.messages.kwargs["messages"][0] == {
        "role": "user",
        "content": "Hello",
    }
    assert client.messages.kwargs["max_tokens"] == 1000


@pytest.mark.asyncio
async def test_claude_provider_requires_credentials_and_model() -> None:
    missing_key = ClaudeProvider(
        client=FakeClient(),
        settings=Settings(anthropic_api_key="", anthropic_model="claude-mock"),
    )
    with pytest.raises(ProviderConfigurationError):
        await missing_key.generate([ChatInput(role="user", content="Hi")])

    missing_model = ClaudeProvider(
        client=FakeClient(),
        settings=Settings(anthropic_api_key="test-key", anthropic_model=""),
    )
    with pytest.raises(ProviderConfigurationError):
        await missing_model.generate([ChatInput(role="user", content="Hi")])
