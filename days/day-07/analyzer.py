import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class LogSummary:
    total_messages: int
    avg_response_ms: float
    max_response_ms: float
    escalation_rate_pct: float
    by_channel: dict[str, int]
    top_topics: list[tuple[str, int]]


def load_chat_logs(file_path: Path) -> list[dict[str, Any]]:
    """Load and validate a JSON array of chat log records."""
    if not file_path.exists():
        raise FileNotFoundError(f"Log file not found: {file_path}")

    raw = json.loads(file_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Expected a JSON list of chat log objects.")
    return raw


def analyze_logs(
    records: list[dict[str, Any]],
    channel_filter: str | None = None,
    top_n: int = 3,
) -> LogSummary:
    """Compute message counts, latency stats, escalation rate, and top topics."""
    filtered = [
        r
        for r in records
        if channel_filter is None or str(r.get("channel", "")).lower() == channel_filter.lower()
    ]

    if not filtered:
        return LogSummary(
            total_messages=0,
            avg_response_ms=0.0,
            max_response_ms=0.0,
            escalation_rate_pct=0.0,
            by_channel={},
            top_topics=[],
        )

    latencies = [float(r.get("response_time_ms", 0)) for r in filtered]
    escalated_count = sum(1 for r in filtered if bool(r.get("escalated", False)))
    channel_counts = Counter(str(r.get("channel", "unknown")).lower() for r in filtered)
    topic_counts = Counter(str(r.get("topic", "general")).lower() for r in filtered)

    return LogSummary(
        total_messages=len(filtered),
        avg_response_ms=round(sum(latencies) / len(latencies), 2),
        max_response_ms=round(max(latencies), 2),
        escalation_rate_pct=round((escalated_count / len(filtered)) * 100, 1),
        by_channel=dict(channel_counts.most_common()),
        top_topics=topic_counts.most_common(top_n),
    )
