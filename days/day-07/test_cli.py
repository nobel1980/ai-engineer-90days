import json
from pathlib import Path

import pytest
from analyzer import analyze_logs, load_chat_logs
from cli import app
from typer.testing import CliRunner

runner = CliRunner()


@pytest.fixture
def sample_log_file(tmp_path: Path) -> Path:
    data = [
        {
            "id": "1",
            "channel": "whatsapp",
            "topic": "visa",
            "response_time_ms": 400,
            "escalated": False,
        },
        {
            "id": "2",
            "channel": "whatsapp",
            "topic": "visa",
            "response_time_ms": 600,
            "escalated": True,
        },
        {
            "id": "3",
            "channel": "web",
            "topic": "hours",
            "response_time_ms": 200,
            "escalated": False,
        },
    ]
    file_path = tmp_path / "logs.json"
    file_path.write_text(json.dumps(data), encoding="utf-8")
    return file_path


def test_analyze_logs_metrics(sample_log_file: Path) -> None:
    records = load_chat_logs(sample_log_file)
    summary = analyze_logs(records, top_n=2)

    assert summary.total_messages == 3
    assert summary.avg_response_ms == 400.0
    assert summary.max_response_ms == 600.0
    assert summary.escalation_rate_pct == 33.3
    assert summary.by_channel == {"whatsapp": 2, "web": 1}
    assert summary.top_topics == [("visa", 2), ("hours", 1)]


def test_analyze_logs_channel_filter(sample_log_file: Path) -> None:
    records = load_chat_logs(sample_log_file)
    summary = analyze_logs(records, channel_filter="whatsapp")

    assert summary.total_messages == 2
    assert summary.avg_response_ms == 500.0
    assert summary.escalation_rate_pct == 50.0


def test_cli_report_json_output(sample_log_file: Path) -> None:
    result = runner.invoke(app, ["--file", str(sample_log_file), "--json"])
    assert result.exit_code == 0

    parsed = json.loads(result.stdout)
    assert parsed["total_messages"] == 3
    assert parsed["by_channel"]["whatsapp"] == 2


def test_cli_missing_file_returns_exit_code_1(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist.json"
    result = runner.invoke(app, ["--file", str(missing)])
    assert result.exit_code == 1
    assert "Log file not found" in result.output
