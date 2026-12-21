from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True, slots=True)
class ChatMessage:
    """Immutable chat message value object."""

    role: Role
    content: str


@dataclass(slots=True)
class LLMResponse:
    """Structured response returned by any provider adapter."""

    provider: str
    model: str
    content: str
    prompt_tokens: int
    completion_tokens: int
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def total_tokens(self) -> int:
        """Computed property combining input and output tokens."""
        return self.prompt_tokens + self.completion_tokens

    def estimate_cost_usd(self, rate_per_1k: float = 0.003) -> float:
        """Calculate estimated request cost in USD."""
        return round((self.total_tokens / 1000) * rate_per_1k, 6)
