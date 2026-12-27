"""درخت تصمیم برچسب روی درصد Laya (بدون regex روی متن)."""
from __future__ import annotations

from dataclasses import dataclass

from laya_chat import LayaScores


@dataclass(frozen=True)
class TagDecision:
    bot_detected: bool
    final: str
    detail: str

    @property
    def display(self) -> str:
        if not self.bot_detected:
            return "مبهم"
        if self.final in ("positive", "negative"):
            return f"bot + {self.final}"
        return "مبهم"


def decide_tag(
    scores: LayaScores,
    *,
    t_bot: float = 0.55,
    t_opinion: float = 0.40,
) -> TagDecision:
    """
    1) bot شناسایی نشد → مبهم
    2) bot شناسایی شد → positive یا negative اگر واضح باشد، وگرنه مبهم
    """
    if scores.bot < t_bot:
        return TagDecision(
            bot_detected=False,
            final="مبهم",
            detail=f"احتمال bot ({scores.bot:.1%}) زیر آستانه {t_bot:.0%} → مبهم",
        )

    pos, neg = scores.positive, scores.negative
    amb, none = scores.ambiguous, scores.none

    if pos < t_opinion and neg < t_opinion:
        return TagDecision(
            bot_detected=True,
            final="مبهم",
            detail="ربات شناسایی شد؛ positive و negative هر دو زیر آستانه نظر → مبهم",
        )

    if max(amb, none) >= max(pos, neg) and max(amb, none) >= t_opinion:
        return TagDecision(
            bot_detected=True,
            final="مبهم",
            detail="ربات شناسایی شد؛ غالب مبهم/none → نظری نداشت → مبهم",
        )

    if pos >= t_opinion and pos > neg:
        return TagDecision(
            bot_detected=True,
            final="positive",
            detail=f"ربات شناسایی شد؛ positive ({pos:.1%}) > negative ({neg:.1%})",
        )

    if neg >= t_opinion and neg > pos:
        return TagDecision(
            bot_detected=True,
            final="negative",
            detail=f"ربات شناسایی شد؛ negative ({neg:.1%}) > positive ({pos:.1%})",
        )

    return TagDecision(
        bot_detected=True,
        final="مبهم",
        detail="ربات شناسایی شد؛ نظر مثبت/منفی نامشخص → مبهم",
    )


def format_decision_report(scores: LayaScores, decision: TagDecision) -> str:
    lines = [
        f"نتیجه برچسب: {decision.display}",
        f"مرحله bot: {'شناسایی شد' if decision.bot_detected else 'شناسایی نشد'}",
        f"مرحله نظر: {decision.final}",
        "",
        decision.detail,
        "",
        "— Laya —",
        f"bot: {scores.bot:.1%}",
        f"positive: {scores.positive:.1%}",
        f"negative: {scores.negative:.1%}",
        f"مبهم: {scores.ambiguous:.1%}",
        f"none: {scores.none:.1%}",
    ]
    return "\n".join(lines)