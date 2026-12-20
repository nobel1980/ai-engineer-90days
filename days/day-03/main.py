import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from exceptions import ApiFetchError, DataValidationError, PipelineError
from storage import export_to_csv, save_raw_json

API_URL = "https://jsonplaceholder.typicode.com/posts"

OUTPUT_DIR = Path(__file__).parent / "output"


def fetch_json_posts(url: str, timeout: int = 10) -> list[dict[str, Any]]:
    """Fetch JSON data from a public API with proper HTTP & JSON error handling."""
    req = urllib.request.Request(url, headers={"User-Agent": "ai-engineer-90days/day-03"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            if response.status != 200:
                raise ApiFetchError(f"Unexpected HTTP status: {response.status}")
            raw_body = response.read().decode("utf-8")
            data = json.loads(raw_body)
    except urllib.error.HTTPError as exc:
        raise ApiFetchError(f"HTTP error {exc.code}: {exc.reason}") from exc
    except urllib.error.URLError as exc:
        raise ApiFetchError(f"Network error reaching {url}: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise DataValidationError(f"Invalid JSON payload: {exc}") from exc

    if not isinstance(data, list) or not data:
        raise DataValidationError("Expected a non-empty JSON list of posts.")

    return data


def transform_posts(posts: list[dict[str, Any]], max_user_id: int = 3) -> list[dict[str, Any]]:
    """Filter and normalize records using control flow and defensive key checks."""
    cleaned: list[dict[str, Any]] = []

    for post in posts:
        user_id = post.get("userId")
        if not isinstance(user_id, int) or user_id > max_user_id:
            continue

        title = str(post.get("title", "")).strip().replace("\n", " ")
        body = str(post.get("body", "")).strip().replace("\n", " ")

        if not title:
            continue

        cleaned.append(
            {
                "post_id": post.get("id"),
                "user_id": user_id,
                "title": title.title(),
                "word_count": len(body.split()),
                "preview": f"{body[:60]}..." if len(body) > 60 else body,
            }
        )

    return cleaned


def main() -> int:
    try:
        print(f"Fetching posts from {API_URL}...")
        raw_posts = fetch_json_posts(API_URL)

        raw_json_path = OUTPUT_DIR / "raw_posts.json"
        save_raw_json(raw_posts, raw_json_path)
        print(f"Saved {len(raw_posts)} raw records -> {raw_json_path}")

        cleaned_rows = transform_posts(raw_posts, max_user_id=3)
        csv_path = OUTPUT_DIR / "filtered_posts.csv"
        written = export_to_csv(cleaned_rows, csv_path)
        print(f"Exported {written} cleaned rows -> {csv_path}")
        return 0

    except PipelineError as exc:
        print(f"[Pipeline Error] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
