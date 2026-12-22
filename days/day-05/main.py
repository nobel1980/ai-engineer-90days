import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Any

import httpx

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("day05_async_fetcher")

ENDPOINTS: dict[str, str] = {
    "users": "https://jsonplaceholder.typicode.com/users/1",
    "posts": "https://jsonplaceholder.typicode.com/posts/1",
    "todos": "https://jsonplaceholder.typicode.com/todos/1",
    "albums": "https://jsonplaceholder.typicode.com/albums/1",
    "comments": "https://jsonplaceholder.typicode.com/comments/1",
}


@dataclass(frozen=True, slots=True)
class FetchResult:
    name: str
    url: str
    status_code: int
    elapsed_ms: float
    payload: dict[str, Any] | None
    error: str | None = None


async def fetch_with_retry(
    client: httpx.AsyncClient,
    name: str,
    url: str,
    max_retries: int = 3,
    base_delay: float = 0.5,
) -> FetchResult:
    """Fetch a single JSON endpoint asynchronously with exponential backoff."""
    start = time.perf_counter()

    for attempt in range(1, max_retries + 1):
        try:
            logger.info("[%s] Attempt %d/%d -> %s", name, attempt, max_retries, url)
            response = await client.get(url)
            response.raise_for_status()
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.info("[%s] Success (%d) in %.1f ms", name, response.status_code, elapsed_ms)
            return FetchResult(
                name=name,
                url=url,
                status_code=response.status_code,
                elapsed_ms=round(elapsed_ms, 2),
                payload=response.json(),
            )
        except (httpx.TimeoutException, httpx.HTTPStatusError, httpx.RequestError) as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            if attempt == max_retries:
                logger.error("[%s] Failed after %d attempts: %s", name, max_retries, exc)
                return FetchResult(
                    name=name,
                    url=url,
                    status_code=getattr(getattr(exc, "response", None), "status_code", 0),
                    elapsed_ms=round(elapsed_ms, 2),
                    payload=None,
                    error=str(exc),
                )

            backoff = base_delay * (2 ** (attempt - 1))
            logger.warning("[%s] Error (%s). Retrying in %.2fs...", name, exc, backoff)
            await asyncio.sleep(backoff)

    raise RuntimeError("Unreachable retry state")


async def fetch_all_concurrently(endpoints: dict[str, str]) -> list[FetchResult]:
    """Execute all HTTP requests concurrently over a shared connection pool."""
    timeout = httpx.Timeout(connect=5.0, read=10.0, write=5.0, pool=5.0)
    async with httpx.AsyncClient(
        timeout=timeout,
        headers={"User-Agent": "ai-engineer-90days/day-05"},
    ) as client:
        tasks = [
            asyncio.create_task(fetch_with_retry(client, name, url))
            for name, url in endpoints.items()
        ]
        return await asyncio.gather(*tasks)


async def main() -> None:
    overall_start = time.perf_counter()
    logger.info("Starting concurrent fetch across %d endpoints...", len(ENDPOINTS))

    results = await fetch_all_concurrently(ENDPOINTS)
    total_ms = (time.perf_counter() - overall_start) * 1000

    succeeded = [r for r in results if r.error is None]
    failed = [r for r in results if r.error is not None]

    print("\n--- Concurrent Fetch Summary ---")
    for r in results:
        if r.payload:
            title_or_name = r.payload.get("name") or r.payload.get("title", "OK")
            print(f"✅ {r.name:<10} | {r.status_code} | {r.elapsed_ms:>6.1f} ms | {title_or_name[:45]}")
        else:
            print(f"❌ {r.name:<10} | ERR | {r.elapsed_ms:>6.1f} ms | {r.error}")

    print(
        f"\nCompleted {len(succeeded)}/{len(results)} requests in {total_ms:.1f} ms total "
        f"(vs. {sum(r.elapsed_ms for r in results):.1f} ms sequential)."
    )
    if failed:
        logger.warning("%d endpoint(s) failed after retries.", len(failed))


if __name__ == "__main__":
    asyncio.run(main())
