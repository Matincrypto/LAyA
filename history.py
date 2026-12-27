"""تاریخچه تحلیل‌های محلی (فایل jsonl)."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from laya_chat import LayaScores

ROOT = Path(__file__).resolve().parent
HISTORY_FILE = ROOT / "analysis_history.jsonl"
MAX_PREVIEW = 100


def _preview(chat: str) -> str:
    one_line = " ".join(chat.strip().split())
    if len(one_line) <= MAX_PREVIEW:
        return one_line
    return one_line[: MAX_PREVIEW - 1] + "…"


def _pct(value: float) -> str:
    return f"{value:.1%}"


def append_record(chat: str, scores: LayaScores) -> dict:
    record = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "bot": scores.bot,
        "positive": scores.positive,
        "negative": scores.negative,
        "ambiguous": scores.ambiguous,
        "none": scores.none,
        "preview": _preview(chat),
        "chat": chat.strip(),
    }
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with HISTORY_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def list_records(limit: int = 200) -> list[dict]:
    if not HISTORY_FILE.is_file():
        return []
    lines = HISTORY_FILE.read_text(encoding="utf-8").splitlines()
    records: list[dict] = []
    for line in lines[-limit:]:
        line = line.strip()
        if not line:
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return records


def history_table(limit: int = 50) -> list[list[str]]:
    rows: list[list[str]] = []
    for rec in reversed(list_records(limit=limit)):
        rows.append(
            [
                rec.get("time", ""),
                _pct(float(rec.get("bot", 0))),
                _pct(float(rec.get("positive", 0))),
                _pct(float(rec.get("negative", 0))),
                _pct(float(rec.get("ambiguous", 0))),
                rec.get("preview", ""),
            ]
        )
    return rows


def clear_history() -> None:
    if HISTORY_FILE.is_file():
        HISTORY_FILE.unlink()


def chat_at_row(row_index: int, limit: int = 50) -> str:
    records = list(reversed(list_records(limit=limit)))
    if row_index < 0 or row_index >= len(records):
        return ""
    return records[row_index].get("chat", "")