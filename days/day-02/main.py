import json
from typing import Any

# Sample omnichannel & manpower ERP data used across exercises
MESSAGES: list[dict[str, Any]] = [
    {"id": "m1", "tenant": "agency_a", "channel": "whatsapp", "text": "Passport status check", "tokens": 18, "handled": True},
    {"id": "m2", "tenant": "agency_a", "channel": "messenger", "text": "Medical report ready", "tokens": 24, "handled": False},
    {"id": "m3", "tenant": "agency_b", "channel": "whatsapp", "text": "Saudi welder visa demand", "tokens": 35, "handled": False},
    {"id": "m4", "tenant": "agency_a", "channel": "web", "text": "Office address?", "tokens": 12, "handled": True},
    {"id": "m5", "tenant": "agency_b", "channel": "instagram", "text": "Passport status check", "tokens": 18, "handled": False},
]

RAW_WEBHOOK = """
{
  "object": "whatsapp_business_account",
  "entry": [{
    "changes": [{
      "value": {
        "metadata": {"phone_number_id": "987654321"},
        "messages": [{"from": "8801700000000", "type": "text", "text": {"body": "আমার পাসপোর্ট স্ট্যাটাস কী?"}}]
      }
    }]
  }]
}
"""


# --- PART 1: Types, Safe Lookups & String Formatting (1-5) ---

def ex01_format_route_key(tenant_id: str, channel: str, user_id: str) -> str:
    """1. Build a Redis session key using f-strings and type hints."""
    return f"session:{tenant_id}:{channel.lower()}:{user_id}"


def ex02_safe_extract_body(payload: dict[str, Any]) -> str:
    """2. Safely traverse nested dicts without KeyError (like PHP ?? or JS ?.)."""
    entries = payload.get("entry", [])
    if not entries:
        return ""
    changes = entries[0].get("changes", [])
    value = changes[0].get("value", {}) if changes else {}
    messages = value.get("messages", [])
    return messages[0].get("text", {}).get("body", "") if messages else ""


def ex03_normalize_phone(phone: str) -> str:
    """3. Clean whitespace/symbols and ensure Bangladesh country code."""
    digits = "".join(ch for ch in phone if ch.isdigit())
    return f"88{digits}" if digits.startswith("01") else digits


def ex04_parse_webhook_json(raw_json: str) -> tuple[str, str]:
    """4. Parse JSON string and return (sender, message_body) as a tuple."""
    data: dict[str, Any] = json.loads(raw_json)
    value = data["entry"][0]["changes"][0]["value"]
    msg = value["messages"][0]
    return msg["from"], ex02_safe_extract_body(data)


def ex05_estimate_cost(tokens: int, rate_per_1k: float = 0.003) -> str:
    """5. Default arguments and formatted currency output."""
    cost = (tokens / 1000) * rate_per_1k
    return f"${cost:.6f}"


# --- PART 2: Lists, Dicts, Sets & Comprehensions (6-12) ---

def ex06_unhandled_whatsapp_ids(msgs: list[dict[str, Any]]) -> list[str]:
    """6. List comprehension with multiple filter conditions."""
    return [m["id"] for m in msgs if m["channel"] == "whatsapp" and not m["handled"]]


def ex07_unique_channels(msgs: list[dict[str, Any]]) -> set[str]:
    """7. Set comprehension to deduplicate active channels."""
    return {m["channel"] for m in msgs}


def ex08_token_lookup_map(msgs: list[dict[str, Any]]) -> dict[str, int]:
    """8. Dict comprehension mapping message_id -> token_count."""
    return {m["id"]: m["tokens"] for m in msgs}


def ex09_group_by_tenant(msgs: list[dict[str, Any]]) -> dict[str, list[str]]:
    """9. Group message IDs by tenant_id using setdefault."""
    grouped: dict[str, list[str]] = {}
    for m in msgs:
        grouped.setdefault(m["tenant"], []).append(m["id"])
    return grouped


def ex10_dedupe_texts_preserve_order(msgs: list[dict[str, Any]]) -> list[str]:
    """10. Deduplicate message texts while keeping original order (dict.fromkeys trick)."""
    return list(dict.fromkeys(m["text"] for m in msgs))


def ex11_pair_candidates_to_slots(candidates: list[str], slots: list[str]) -> list[tuple[str, str]]:
    """11. Pair two lists together using zip()."""
    return list(zip(candidates, slots))


def ex12_rank_by_tokens(msgs: list[dict[str, Any]]) -> list[str]:
    """12. Sort dicts by a key descending and enumerate rank (1-based)."""
    ranked = sorted(msgs, key=lambda m: m["tokens"], reverse=True)
    return [f"#{idx}: {m['id']} ({m['tokens']} tok)" for idx, m in enumerate(ranked, start=1)]


# --- PART 3: Functions, *args, **kwargs & JS/PHP Translations (13-20) ---

def ex13_merge_headers(base: dict[str, str], **extra_headers: str) -> dict[str, str]:
    """13. Merge dicts with **kwargs and Python 3.9+ | union operator."""
    return base | extra_headers


def ex14_sum_batch_tokens(*token_counts: int) -> int:
    """14. Accept variable positional arguments with *args."""
    return sum(token_counts)


def ex15_build_llm_payload(model: str, prompt: str, **options: Any) -> dict[str, Any]:
    """15. Build a clean API request dict, omitting None values."""
    clean_opts = {k: v for k, v in options.items() if v is not None}
    return {"model": model, "prompt": prompt, **clean_opts}


def ex16_chunk_list(items: list[Any], size: int) -> list[list[Any]]:
    """16. JS/PHP array_chunk equivalent using list slicing."""
    return [items[i : i + size] for i in range(0, len(items), size)]


def ex17_any_high_token_message(msgs: list[dict[str, Any]], threshold: int = 30) -> bool:
    """17. JS Array.some() equivalent using Python's any()."""
    return any(m["tokens"] > threshold for m in msgs)


def ex18_all_have_text(msgs: list[dict[str, Any]]) -> bool:
    """18. JS Array.every() equivalent using Python's all()."""
    return all(bool(m.get("text", "").strip()) for m in msgs)


def ex19_find_first_unhandled(msgs: list[dict[str, Any]], tenant: str) -> dict[str, Any] | None:
    """19. JS Array.find() equivalent using next() with a generator expression."""
    return next((m for m in msgs if m["tenant"] == tenant and not m["handled"]), None)


def ex20_serialize_summary(msgs: list[dict[str, Any]]) -> str:
    """20. Combine comprehensions + json.dumps (PHP json_encode equivalent)."""
    summary = {
        "total_messages": len(msgs),
        "total_tokens": sum(m["tokens"] for m in msgs),
        "pending_count": sum(1 for m in msgs if not m["handled"]),
        "channels": sorted(ex07_unique_channels(msgs)),
    }
    return json.dumps(summary, ensure_ascii=False, indent=2)


def main() -> None:
    print("01:", ex01_format_route_key("agency_a", "WhatsApp", "8801700000000"))
    print("02:", ex02_safe_extract_body(json.loads(RAW_WEBHOOK)))
    print("03:", ex03_normalize_phone("+88 01711-223344"), "|", ex03_normalize_phone("01811223344"))
    print("04:", ex04_parse_webhook_json(RAW_WEBHOOK))
    print("05:", ex05_estimate_cost(1250))
    print("06:", ex06_unhandled_whatsapp_ids(MESSAGES))
    print("07:", ex07_unique_channels(MESSAGES))
    print("08:", ex08_token_lookup_map(MESSAGES))
    print("09:", ex09_group_by_tenant(MESSAGES))
    print("10:", ex10_dedupe_texts_preserve_order(MESSAGES))
    print("11:", ex11_pair_candidates_to_slots(["Rahim", "Karim"], ["10:00 AM", "10:30 AM"]))
    print("12:", ex12_rank_by_tokens(MESSAGES))
    print("13:", ex13_merge_headers({"Content-Type": "application/json"}, Authorization="Bearer xyz"))
    print("14:", ex14_sum_batch_tokens(18, 24, 35, 12))
    print("15:", ex15_build_llm_payload("claude-sonnet-4-6", "Hi", temperature=0.2, top_p=None))
    print("16:", ex16_chunk_list(["m1", "m2", "m3", "m4", "m5"], 2))
    print("17:", ex17_any_high_token_message(MESSAGES, 30))
    print("18:", ex18_all_have_text(MESSAGES))
    print("19:", ex19_find_first_unhandled(MESSAGES, "agency_a"))
    print("20:\n" + ex20_serialize_summary(MESSAGES))


if __name__ == "__main__":
    main()
