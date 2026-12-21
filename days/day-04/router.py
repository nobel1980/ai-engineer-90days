from abc import ABC, abstractmethod

from decorators import measure_latency, retry_on_error
from models import ChatMessage, LLMResponse


class BaseLLMProvider(ABC):
    """Abstract base class defining the contract for all LLM provider adapters."""

    def __init__(self, model: str) -> None:
        self.model = model

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Unique identifier for the provider."""

    @abstractmethod
    def generate(self, messages: list[ChatMessage]) -> LLMResponse:
        """Generate a completion from a list of typed chat messages."""


class MockAnthropicProvider(BaseLLMProvider):
    """Simulated Claude adapter demonstrating inheritance and transient retry handling."""

    def __init__(self, model: str = "claude-sonnet-4-6", fail_first: bool = False) -> None:
        super().__init__(model)
        self._fail_first = fail_first
        self._calls = 0

    @property
    def provider_name(self) -> str:
        return "anthropic"

    @measure_latency
    @retry_on_error(max_attempts=3)
    def generate(self, messages: list[ChatMessage]) -> LLMResponse:
        self._calls += 1
        if self._fail_first and self._calls == 1:
            raise RuntimeError("Simulated 429 rate-limit spike")

        last_user_msg = next((m.content for m in reversed(messages) if m.role == "user"), "")
        reply = f"[Claude Reply] Processed: {last_user_msg}"
        return LLMResponse(
            provider=self.provider_name,
            model=self.model,
            content=reply,
            prompt_tokens=sum(len(m.content.split()) for m in messages) * 2,
            completion_tokens=len(reply.split()) * 2,
        )


class MockOpenAIProvider(BaseLLMProvider):
    """Simulated OpenAI adapter for fallback routing."""

    def __init__(self, model: str = "gpt-4o-mini") -> None:
        super().__init__(model)

    @property
    def provider_name(self) -> str:
        return "openai"

    @measure_latency
    def generate(self, messages: list[ChatMessage]) -> LLMResponse:
        last_user_msg = next((m.content for m in reversed(messages) if m.role == "user"), "")
        reply = f"[OpenAI Fallback] Processed: {last_user_msg}"
        return LLMResponse(
            provider=self.provider_name,
            model=self.model,
            content=reply,
            prompt_tokens=sum(len(m.content.split()) for m in messages) * 2,
            completion_tokens=len(reply.split()) * 2,
        )
