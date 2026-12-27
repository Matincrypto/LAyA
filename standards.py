"""نمونه‌های استاندارد برای UI."""
from __future__ import annotations

import json
from pathlib import Path

from laya_chat import analyze_chat_input
from tag_decision import decide_tag, format_decision_report

ROOT = Path(__file__).resolve().parent
STANDARD_FILE = ROOT / "dataset" / "standard_examples.json"


def load_chat_from_source(source: str) -> str:
    path = ROOT / source
    if not path.is_file():
        raise FileNotFoundError(f"فایل منبع نیست: {source}")
    return path.read_text(encoding="utf-8")


def list_standards() -> list[dict]:
    return json.loads(STANDARD_FILE.read_text(encoding="utf-8"))


def standards_table() -> list[list[str]]:
    rows: list[list[str]] = []
    for ex in list_standards():
        rows.append([ex["title"], ex["source"], ex["expect"], ex["why"]])
    return rows


def load_standard_chat(key: str) -> str:
    for ex in list_standards():
        if ex["key"] == key:
            return load_chat_from_source(ex["source"])
    raise ValueError("نمونه استاندارد پیدا نشد.")


def run_standard_check(key: str) -> tuple[str, str, str, bool]:
    """برمی‌گرداند: chat, report, expect, matches."""
    ex = next(e for e in list_standards() if e["key"] == key)
    chat = load_chat_from_source(ex["source"])
    report_s, scores, _c, _f, _r = analyze_chat_input(chat)
    decision = decide_tag(scores)
    full = format_decision_report(scores, decision)
    expect = ex["expect"]
    match = decision.display == expect
    status = "✓ مطابق انتظار" if match else f"✗ انتظار {expect} — فعلی {decision.display}"
    full += f"\n\n{status}\n(انتظار برچسب: {expect})"
    return chat, full, expect, match