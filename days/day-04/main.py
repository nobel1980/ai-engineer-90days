from decorators import trace_span
from models import ChatMessage
from router import BaseLLMProvider, MockAnthropicProvider, MockOpenAIProvider


def run_completion(provider: BaseLLMProvider, prompt: str) -> None:
    """Polymorphic helper accepting any BaseLLMProvider implementation."""
    conversation = [
        ChatMessage(role="system", content="You are a bilingual Manpower ERP assistant."),
        ChatMessage(role="user", content=prompt),
    ]
    response = provider.generate(conversation)
    print(f"Provider : {response.provider} ({response.model})")
    print(f"Output   : {response.content}")
    print(f"Tokens   : {response.total_tokens} (${response.estimate_cost_usd():.6f})\n")


def main() -> None:
    with trace_span("day-04-llm-router-demo"):
        primary = MockAnthropicProvider(fail_first=True)
        fallback = MockOpenAIProvider()

        run_completion(primary, "Check passport verification status for candidate #1042")
        run_completion(fallback, "Summarize today's Saudi welding demand pipeline")


if __name__ == "__main__":
    main()
