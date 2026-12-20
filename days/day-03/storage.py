import csv
import json
from pathlib import Path
from typing import Any

from exceptions import FileExportError


def save_raw_json(records: list[dict[str, Any]], output_path: Path) -> None:
    """Write raw API records to a formatted UTF-8 JSON file."""
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
    except OSError as exc:
        raise FileExportError(f"Failed to write JSON to {output_path}: {exc}") from exc


def export_to_csv(rows: list[dict[str, Any]], output_path: Path) -> int:
    """Export cleaned dictionary rows to a CSV file and return the row count."""
    if not rows:
        return 0

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = list(rows[0].keys())
        with output_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        return len(rows)
    except OSError as exc:
        raise FileExportError(f"Failed to write CSV to {output_path}: {exc}") from exc
