from collections import Counter
from collections.abc import Iterator
from functools import lru_cache
from itertools import batched
from pathlib import Path


# 1. Memory-efficient generator streaming log lines
def stream_non_empty_lines(lines: list[str]) -> Iterator[str]:
    for line in lines:
        cleaned = line.strip()
        if cleaned:
            yield cleaned


# 2. Python 3.12 itertools.batched for chunking embedding requests
def batch_texts(texts: list[str], batch_size: int = 3) -> list[tuple[str, ...]]:
    return list(batched(texts, batch_size))


# 3. collections.Counter for top intent frequency
def top_intents(intents: list[str], n: int = 2) -> list[tuple[str, int]]:
    return Counter(intents).most_common(n)


# 4. Memoization with functools.lru_cache
@lru_cache(maxsize=64)
def normalize_trade_code(raw_trade: str) -> str:
    return raw_trade.strip().upper().replace(" ", "_")


# 5. pathlib recursive file discovery
def count_python_files(root: Path) -> int:
    return sum(1 for _ in root.rglob("*.py"))
