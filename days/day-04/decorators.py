import functools
import time
from collections.abc import Callable
from contextlib import contextmanager
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


def measure_latency(func: Callable[P, R]) -> Callable[P, R]:
    """Decorator that logs execution time in milliseconds for any typed function."""

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed_ms = (time.perf_counter() - start) * 1000
        print(f"[Telemetry] {func.__name__} completed in {elapsed_ms:.2f} ms")
        return result

    return wrapper


def retry_on_error(max_attempts: int = 3) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Parameterized decorator that retries transient failures up to max_attempts."""

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            last_exc: Exception | None = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except RuntimeError as exc:
                    last_exc = exc
                    print(f"[Retry {attempt}/{max_attempts}] {func.__name__} failed: {exc}")
            raise RuntimeError(f"{func.__name__} failed after {max_attempts} attempts") from last_exc

        return wrapper

    return decorator


@contextmanager
def trace_span(span_name: str):
    """Context manager for grouping multi-step agent or API operations."""
    print(f"--> Entering span: {span_name}")
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed_ms = (time.perf_counter() - start) * 1000
        print(f"<-- Exiting span: {span_name} ({elapsed_ms:.2f} ms)")
