import functools
import logging
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import ParamSpec, TypeVar

logger = logging.getLogger("llm_router.telemetry")

P = ParamSpec("P")
R = TypeVar("R")


def measure_latency(func: Callable[P, R]) -> Callable[P, R]:
    """Decorator that logs execution time in milliseconds for any typed function."""

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info("%s completed in %.2f ms", func.__name__, elapsed_ms)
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
                    logger.warning(
                        "Retry %d/%d for %s failed: %s",
                        attempt,
                        max_attempts,
                        func.__name__,
                        exc,
                    )
            raise RuntimeError(
                f"{func.__name__} failed after {max_attempts} attempts"
            ) from last_exc

        return wrapper

    return decorator


@contextmanager
def trace_span(span_name: str) -> Iterator[None]:
    """Context manager for grouping multi-step agent or API operations."""
    logger.info("Entering span: %s", span_name)
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info("Exiting span: %s (%.2f ms)", span_name, elapsed_ms)
