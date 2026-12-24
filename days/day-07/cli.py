import json
from dataclasses import asdict
from pathlib import Path
from typing import Annotated

import typer
from analyzer import analyze_logs, load_chat_logs

app = typer.Typer(help="Omnichannel JSON Chat Log Analyzer CLI")

DEFAULT_LOG_PATH = Path(__file__).parent / "sample_chat_logs.json"


@app.command()
def report(
    log_file: Annotated[
        Path,
        typer.Option("--file", "-f", help="Path to JSON chat log file"),
    ] = DEFAULT_LOG_PATH,
    channel: Annotated[
        str | None,
        typer.Option("--channel", "-c", help="Filter by channel (e.g., whatsapp, messenger)"),
    ] = None,
    top_n: Annotated[
        int,
        typer.Option("--top", "-n", help="Number of top topics to display"),
    ] = 3,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Output summary as raw JSON"),
    ] = False,
) -> None:
    """Analyze omnichannel chat logs and print operational metrics."""
    try:
        records = load_chat_logs(log_file)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    summary = analyze_logs(records, channel_filter=channel, top_n=top_n)

    if as_json:
        typer.echo(json.dumps(asdict(summary), indent=2))
        return

    header = (
        f"Chat Log Summary ({channel.upper()})" if channel else "Chat Log Summary (ALL CHANNELS)"
    )
    typer.secho(f"\n=== {header} ===", fg=typer.colors.CYAN, bold=True)
    typer.echo(f"Total Messages  : {summary.total_messages}")
    typer.echo(f"Avg Response    : {summary.avg_response_ms:.2f} ms")
    typer.echo(f"Max Response    : {summary.max_response_ms:.2f} ms")
    typer.echo(f"Escalation Rate : {summary.escalation_rate_pct:.1f}%")

    typer.secho("\nMessages by Channel:", bold=True)
    for ch, count in summary.by_channel.items():
        typer.echo(f"  - {ch:<12}: {count}")

    typer.secho(f"\nTop {top_n} Topics:", bold=True)
    for topic, count in summary.top_topics:
        typer.echo(f"  - {topic:<18}: {count}")


if __name__ == "__main__":
    app()
