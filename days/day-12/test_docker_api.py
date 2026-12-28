from pathlib import Path
from unittest.mock import patch

import docker_api
from bonus_exercises import (
    batch_texts,
    count_python_files,
    normalize_trade_code,
    stream_non_empty_lines,
    top_intents,
)
from fastapi.testclient import TestClient

client = TestClient(docker_api.app)


def test_health_endpoint_healthy_and_degraded() -> None:
    with (
        patch.object(docker_api, "check_postgres", return_value=True),
        patch.object(docker_api, "check_redis", return_value=True),
    ):
        ok = client.get("/health")
        assert ok.status_code == 200
        assert ok.json() == {"status": "healthy", "postgres": True, "redis": True}

    with (
        patch.object(docker_api, "check_postgres", return_value=True),
        patch.object(docker_api, "check_redis", return_value=False),
    ):
        degraded = client.get("/health")
        assert degraded.status_code == 503


def test_bonus_python_exercises() -> None:
    assert list(stream_non_empty_lines([" hi ", "", "  ", "bye"])) == ["hi", "bye"]
    assert batch_texts(["a", "b", "c", "d"], batch_size=2) == [("a", "b"), ("c", "d")]
    assert top_intents(["visa", "passport", "visa", "medical", "visa"], n=2) == [
        ("visa", 3),
        ("passport", 1),
    ]
    assert normalize_trade_code("  pipe welder ") == "PIPE_WELDER"
    assert count_python_files(Path("days/day-12")) >= 2
