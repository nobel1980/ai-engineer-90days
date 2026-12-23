import logging

import pytest
from decorators import measure_latency, retry_on_error, trace_span
from models import ChatMessage, LLMResponse
from router import BaseLLMProvider, MockAnthropicProvider, MockOpenAIProvider


@pytest.fixture
def sample_conversation() -> list[ChatMessage]:
    return [
        ChatMessage(role="system", content="You are a helpful Manpower ERP assistant."),
        ChatMessage(role="user", content="Verify passport expiry for candidate #204"),
    ]


@pytest.mark.parametrize(
    ("prompt_tokens", "completion_tokens", "rate", "expected_total", "expected_cost"),
    [
        (500, 500, 0.003, 1000, 0.003),
        (250, 750, 0.010, 1000, 0.010),
        (0, 0, 0.003, 0, 0.0),
    ],
)
def test_llm_response_cost_parametrized(
    prompt_tokens: int,
    completion_tokens: int,
    rate: float,
    expected_total: int,
    expected_cost: float,
) -> None:
    res = LLMResponse(
        provider="anthropic",
        model="claude-sonnet-4-6",
        content="Verified",
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
    )
    assert res.total_tokens == expected_total
    assert res.estimate_cost_usd(rate_per_1k=rate) == expected_cost


def test_trace_span_logs_entry_and_exit(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger="llm_router.telemetry"):
        with trace_span("unit-test-span"):
            pass

    assert "Entering span: unit-test-span" in caplog.text
    assert "Exiting span: unit-test-span" in caplog.text


def test_provider_exhausts_retries_when_always_failing(
    sample_conversation: list[ChatMessage],
    caplog: pytest.LogCaptureFixture,
) -> None:
    class DownProvider(BaseLLMProvider):
        @property
        def provider_name(self) -> str:
            return "down-provider"

        @measure_latency
        @retry_on_error(max_attempts=3)
        def generate(self, messages: list[ChatMessage]) -> LLMResponse:
            raise RuntimeError("503 upstream timeout")

    provider = DownProvider(model="test-model")

    with caplog.at_level(logging.WARNING, logger="llm_router.telemetry"):
        with pytest.raises(RuntimeError, match="failed after 3 attempts"):
            provider.generate(sample_conversation)

    assert "Retry 1/3" in caplog.text
    assert "Retry 3/3" in caplog.text


def test_providers_handle_conversation_fixture(sample_conversation: list[ChatMessage]) -> None:
    claude = MockAnthropicProvider()
    openai = MockOpenAIProvider()

    r1 = claude.generate(sample_conversation)
    r2 = openai.generate(sample_conversation)

    assert r1.provider == "anthropic"
    assert r2.provider == "openai"
    assert "candidate #204" in r1.content
    assert "candidate #204" in r2.content
