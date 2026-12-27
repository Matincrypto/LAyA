"""برچسب‌گذاری چت با Laya: آگاهی از ربات و نگرش کاربر (درصد)."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from laya import Router

ROLE_LABELS = {
    "user": "کاربر",
    "customer": "کاربر",
    "client": "کاربر",
    "کاربر": "کاربر",
    "agent": "پشتیبان",
    "support": "پشتیبان",
    "operator": "پشتیبان",
    "پشتیبان": "پشتیبان",
    "کارشناس": "پشتیبان",
    "expert": "پشتیبان",
    "bot": "ربات",
    "assistant": "ربات",
    "system": "سیستم",
    "سیستم": "سیستم",
}

BOT_TAG_QUESTIONS = {
    "bot_awareness": {
        "type": "noul",
        "instructions": (
            "در `conversation` آیا این چت در بافت **ربات یا هوش مصنوعی** است؟ "
            "بله: کاربر بپرسد ربات/AI هستید؛ یا پشتیبان بگوید دستیار هوش مصنوعی/ربات است؛ "
            "یا کاربر مستقیم به بودن ربات واکنش نشان دهد. "
            "خیر: فقط پشتیبانی عادی (واریز، کمپین، فنی) و هیچ بافت ربات/AI نیست."
        ),
        "criteria": {
            "true": "مکالمه درباره یا در بافت صحبت با ربات/هوش مصنوعی است",
            "false": "مکالمه پشتیبانی عادی است و بافت ربات/AI ندارد",
        },
    },
    "bot_attitude": {
        "type": "choice",
        "instructions": (
            "تصمیم را عمدتاً از `user_tail` بگیر (آخرین پیام‌های کاربر). `conversation` فقط برای زمینه. "
            "سوال: آیا کاربر **در نهایت** با ربات ادامه می‌دهد و راضی است یا انسان می‌خواهد؟ "
            "شکایت از جایزه/تأخیر/مبلغ = negative **نیست**. "
            "«رباتین؟» یا گله از سرعت تایپ = negative **نیست** اگر در user_tail بگوید نه همین خوبه و تعریف کند. "
            "positive: در user_tail انسان را رد می‌کند (نه/همین خوبه) و ادامه می‌دهد یا دمت گرم/خیالم راحت شد. "
            "negative: در user_tail می‌خواهد وصل به انسان. ambiguous: بدون انتخاب روشن. none: بافت ربات نبود."
        ),
        "criteria": {
            "none": "ربات/AI موضوع مکالمه نبوده",
            "positive": "رد کردن انسان و ادامه با ربات + رضایت از تجربه رباتی در پایان",
            "negative": "درخواست یا پذیرش وصل شدن به انسان به‌جای ربات",
            "ambiguous": "قطع گفتگو بدون انتخاب روشن بین ربات و انسان",
        },
    },
}

_SPEAKER_LINE = re.compile(
    r"^(کاربر|کارشناس|پشتیبان|user|agent|customer|support)\s*[:：]\s*(.*)$",
    re.IGNORECASE,
)

_PREFIX_ROLE = {
    "کاربر": "کاربر",
    "user": "کاربر",
    "customer": "کاربر",
    "کارشناس": "پشتیبان",
    "پشتیبان": "پشتیبان",
    "agent": "پشتیبان",
    "support": "پشتیبان",
}

_METADATA_CONTENT = frozenset({"agent", "system", "bot"})

_router: Router | None = None


def get_router() -> Router:
    global _router
    if _router is None:
        _router = Router()
    return _router


def _normalize_role(raw: Any) -> str:
    key = str(raw or "unknown").strip().lower()
    return ROLE_LABELS.get(key, str(raw or "نامشخص").strip() or "نامشخص")


def _message_text(msg: dict[str, Any]) -> str:
    for field in ("content", "text", "message", "body", "msg"):
        val = msg.get(field)
        if val is not None and str(val).strip():
            return str(val).strip()
    return ""


def _message_role(msg: dict[str, Any]) -> str:
    for field in ("role", "sender", "from", "author", "side"):
        if field in msg:
            return _normalize_role(msg[field])
    return "نامشخص"


def _extract_messages(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [m for m in data if isinstance(m, dict)]
    if not isinstance(data, dict):
        raise ValueError("JSON باید آرایه پیام‌ها یا آبجکت با کلید messages/chat باشد.")

    for key in ("messages", "chat", "conversation", "items", "data"):
        if key in data and isinstance(data[key], list):
            return [m for m in data[key] if isinstance(m, dict)]

    raise ValueError(
        "کلید messages یا chat پیدا نشد. نمونه:\n"
        '{"messages": [{"role": "user", "content": "..."}, {"role": "agent", "content": "..."}]}'
    )


def format_user_tail(messages: list[dict[str, Any]], *, last_n: int = 8) -> str:
    parts: list[str] = []
    for msg in messages:
        role = msg.get("role") or _message_role(msg)
        if role != "کاربر":
            continue
        text = msg.get("content") or _message_text(msg)
        if text:
            parts.append(text)
    if not parts:
        return "• (بدون پیام کاربر)"
    tail = parts[-last_n:]
    return "\n".join(f"• {t}" for t in tail)


def format_user_lines(messages: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for msg in messages:
        role = msg.get("role") or _message_role(msg)
        if role != "کاربر":
            continue
        text = msg.get("content") or _message_text(msg)
        if text:
            parts.append(f"• {text}")
    if not parts:
        return "• (بدون پیام کاربر)"
    return "\n".join(parts)


def build_laya_state(messages: list[dict[str, Any]]) -> dict[str, str]:
    return {
        "conversation": format_conversation(messages),
        "user_lines": format_user_lines(messages),
        "user_tail": format_user_tail(messages),
    }


def format_conversation(messages: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for msg in messages:
        text = _message_text(msg)
        if not text:
            continue
        role = _message_role(msg)
        lines.append(f"[{role}] {text}")
    if not lines:
        raise ValueError("هیچ پیام با متن (content/text) در JSON نیست.")
    return "\n".join(lines)


def parse_chat_json(raw: str) -> tuple[str, list[dict[str, Any]]]:
    raw = raw.strip()
    if not raw:
        raise ValueError("JSON خالی است.")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON نامعتبر: {e}") from e
    messages = _extract_messages(data)
    if not messages:
        raise ValueError("لیست پیام‌ها خالی است.")
    return format_conversation(messages), messages


def _prefix_to_display_role(prefix: str) -> str:
    key = prefix.strip().lower()
    for fa, label in _PREFIX_ROLE.items():
        if key == fa.lower():
            return label
    return _normalize_role(prefix)


def _skip_message_content(content: str) -> bool:
    token = content.strip().lower()
    return not token or token in _METADATA_CONTENT


def parse_line_transcript(raw: str) -> tuple[str, list[dict[str, Any]]]:
    """فرمت خط‌به‌خط: کاربر: ... / کارشناس: ..."""
    raw = raw.strip()
    if not raw:
        raise ValueError("متن مکالمه خالی است.")

    messages: list[dict[str, Any]] = []
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = _SPEAKER_LINE.match(stripped)
        if match:
            prefix, content = match.group(1), match.group(2).strip()
            if _skip_message_content(content):
                continue
            messages.append(
                {
                    "role": _prefix_to_display_role(prefix),
                    "content": content,
                }
            )
            continue
        if messages:
            prev = messages[-1]["content"]
            messages[-1]["content"] = f"{prev}\n{stripped}"
            continue
        raise ValueError(
            "هر خط باید با «کاربر:» یا «کارشناس:» شروع شود، "
            f"یا به پیام قبلی چسبیده باشد. خط نامعتبر: {stripped[:80]}"
        )

    if not messages:
        raise ValueError("پیام معتبری پیدا نشد (شاید فقط خطوط متادیتا مثل «کارشناس: agent» باشد).")
    return format_conversation(messages), messages


def _looks_like_line_transcript(raw: str) -> bool:
    for line in raw.splitlines():
        line = line.strip()
        if line and _SPEAKER_LINE.match(line):
            return True
    return False


def strip_utf8_bom(text: str) -> str:
    return text.lstrip("\ufeff")


def parse_chat_input(raw: str) -> tuple[str, list[dict[str, Any]], str]:
    """JSON یا متن خط‌به‌خط؛ برمی‌گرداند: conversation، messages، format_used."""
    raw = strip_utf8_bom(raw).strip()
    if not raw:
        raise ValueError("ورودی خالی است.")

    if raw[0] in "{[":
        try:
            conv, msgs = parse_chat_json(raw)
            return conv, msgs, "json"
        except ValueError as json_err:
            if _looks_like_line_transcript(raw):
                conv, msgs = parse_line_transcript(raw)
                return conv, msgs, "line_transcript"
            raise json_err

    if _looks_like_line_transcript(raw):
        conv, msgs = parse_line_transcript(raw)
        return conv, msgs, "line_transcript"

    raise ValueError(
        "فرمت ناشناخته. یا JSON با messages بدهید، یا متن با پیشوند کاربر:/کارشناس: در هر خط."
    )


@dataclass(frozen=True)
class LayaScores:
    """فقط درصدهای خام Laya — بدون انتخاب تگ."""

    bot: float
    positive: float
    negative: float
    ambiguous: float
    none: float

    def as_dict(self) -> dict[str, float]:
        return {
            "bot": self.bot,
            "positive": self.positive,
            "negative": self.negative,
            "ambiguous": self.ambiguous,
            "none": self.none,
        }


def scores_from_laya_result(result: dict[str, Any]) -> LayaScores:
    answers = result.get("answers") or {}
    bot_p = float((answers.get("bot_awareness") or {}).get("noul") or 0.0)
    probs = (answers.get("bot_attitude") or {}).get("probabilities") or {}
    if not isinstance(probs, dict):
        probs = {}
    return LayaScores(
        bot=bot_p,
        positive=float(probs.get("positive") or 0.0),
        negative=float(probs.get("negative") or 0.0),
        ambiguous=float(probs.get("ambiguous") or 0.0),
        none=float(probs.get("none") or 0.0),
    )


def format_scores_report(scores: LayaScores) -> str:
    return "\n".join(
        [
            f"bot: {scores.bot:.1%}",
            f"positive: {scores.positive:.1%}",
            f"negative: {scores.negative:.1%}",
            f"مبهم: {scores.ambiguous:.1%}",
            f"none: {scores.none:.1%}",
        ]
    )


def analyze_chat_input(
    chat_input: str,
    *,
    max_len: int = 8192,
) -> tuple[str, LayaScores, str, str, dict[str, Any]]:
    _conversation, messages, fmt = parse_chat_input(chat_input)
    state = build_laya_state(messages)

    router = get_router()
    result = router.predict(
        state,
        BOT_TAG_QUESTIONS,
        model="multilingual",
        max_len=max_len,
    )
    scores = scores_from_laya_result(result)
    summary = format_scores_report(scores)
    return summary, scores, state["conversation"], fmt, result


def analyze_chat_json(
    chat_json: str,
    *,
    max_len: int = 8192,
) -> tuple[str, LayaScores, str, dict[str, Any]]:
    summary, scores, conv, _fmt, result = analyze_chat_input(
        chat_json, max_len=max_len
    )
    return summary, scores, conv, result


def analyze_chat_input_safe(
    chat_input: str,
) -> tuple[str, LayaScores | None, str, dict[str, Any] | None]:
    try:
        summary, scores, _conv, _fmt, result = analyze_chat_input(chat_input)
        return summary, scores, _fmt, result
    except ValueError as e:
        return str(e), None, "", None