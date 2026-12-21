from dataclasses import FrozenInstanceError
import pytest

from decorators import retry_on_error
from models import ChatMessage, LLMResponse
from router import MockAnthropicProvider, MockOpenAIProvider


def test_chat_message_is_immutable() -> None:
    msg = ChatMessage(role="user", content="Hello")
    with pytest.raises(FrozenInstanceError):
        msg.content = "Changed"  # type: ignore[misc]


def test_llm_response_tokens_and_cost() -> None:
    res = LLMResponse(
        provider="anthropic",
        model="claude-sonnet-4-6",
        content="OK",
        prompt_tokens=400,
        completion_tokens=600,
    )
    assert res.total_tokens == 1000
    assert res.estimate_cost_usd(rate_per_1k=0.003) == 0.003


def test_retry_decorator_recovers_after_transient_error() -> None:
    attempts = 0

    @retry_on_error(max_attempts=3)
    def flaky_call() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 2:
            raise RuntimeError("Temporary 429 rate limit")
        return "recovered"

    assert flaky_call() == "recovered"
    assert attempts == 2


def test_retry_decorator_raises_after_max_attempts() -> None:
    @retry_on_error(max_attempts=2)
    def always_fails() -> str:
        raise RuntimeError("Service unavailable")

    with pytest.raises(RuntimeError, match="failed after 2 attempts"):
        always_fails()


def test_anthropic_provider_recovers_on_first_failure() -> None:
    provider = MockAnthropicProvider(fail_first=True)
    messages = [ChatMessage(role="user", content="Check visa status")]
    response = provider.generate(messages)

    assert response.provider == "anthropic"
    assert "Check visa status" in response.content
    assert response.total_tokens > 0


def test_openai_provider_generates_fallback_reply() -> None:
    provider = MockOpenAIProvider(model="gpt-4o-mini")
    messages = [ChatMessage(role="user", content="Summarize demand")]
    response = provider.generate(messages)

    assert response.provider == "openai"
    assert response.model == "gpt-4o-mini"
    assert "Summarize demand" in response.content
