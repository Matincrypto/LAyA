"""تحلیل چت از ترمینال، stdin، یا یک فایل ثابت chat_input.txt."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from laya_chat import analyze_chat_input, parse_chat_input

ROOT = Path(__file__).resolve().parent
DEFAULT_CHAT_FILE = ROOT / "chat_input.txt"


def configure_console_utf8() -> None:
    """نمایش درست فارسی در PowerShell / CMD (ویندوز)."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
            sys.stdin.reconfigure(encoding="utf-8")
        except (OSError, ValueError):
            pass


def read_interactive() -> str:
    print(
        "متن مکالمه را paste کنید (فرمت کاربر: / کارشناس:).\n"
        "پایان ورود: یک خط خالی و Enter (یا Ctrl+Z و Enter در CMD).\n"
        "—" * 40,
        flush=True,
    )
    lines: list[str] = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if not line.strip():
            if lines:
                break
            continue
        lines.append(line)
    text = "\n".join(lines).strip()
    if not text:
        raise ValueError("ورودی خالی بود.")
    return text


def resolve_raw_text(args: argparse.Namespace) -> tuple[str, str]:
    """برمی‌گرداند: متن، توضیح منبع ورودی."""
    if args.path is not None:
        if str(args.path) == "-":
            raw = sys.stdin.read()
            if not raw.strip():
                raise ValueError("ورودی stdin خالی است.")
            return raw, "stdin"
        path = args.path.expanduser().resolve()
        if not path.is_file():
            raise ValueError(f"فایل پیدا نشد: {path}")
        return path.read_text(encoding="utf-8"), str(path)

    if args.interactive:
        return read_interactive(), "ترمینال (paste)"

    if DEFAULT_CHAT_FILE.is_file():
        raw = DEFAULT_CHAT_FILE.read_text(encoding="utf-8").strip()
        if raw:
            return DEFAULT_CHAT_FILE.read_text(encoding="utf-8"), f"فایل ثابت {DEFAULT_CHAT_FILE.name}"

    return read_interactive(), "ترمینال (paste)"


def run_analysis(
    raw: str,
    *,
    pretty: bool,
    source: str,
) -> int:
    try:
        _, _, fmt = parse_chat_input(raw)
        summary, scores, _conv, _fmt2, result = analyze_chat_input(raw)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 1

    print(f"منبع ورودی: {source}")
    print(f"فرمت تشخیص‌داده‌شده: {fmt}")
    print()
    print(summary)
    if pretty:
        print("\n--- Laya JSON ---")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    print("\n--- meta ---")
    print(json.dumps(scores.as_dict(), ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    configure_console_utf8()

    parser = argparse.ArgumentParser(
        description="تحلیل چت برای برچسب bot / positive / negative",
        epilog=(
            "نمونه‌ها:\n"
            "  python analyze_chat.py\n"
            "      → اگر chat_input.txt پر باشد از همان می‌خواند؛ وگرنه paste در ترمینال\n"
            "  python analyze_chat.py -i\n"
            "      → همیشه paste در ترمینال\n"
            "  python analyze_chat.py chat_input.txt\n"
            "  Get-Content chat_input.txt | python analyze_chat.py -\n"
            "\n"
            "برای فارسی در PowerShell: chcp 65001"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "path",
        nargs="?",
        type=Path,
        help="مسیر فایل، یا - برای stdin؛ بدون آرگومان → chat_input.txt یا paste",
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="ورود با paste در ترمینال (نه chat_input.txt)",
    )
    parser.add_argument("--pretty", action="store_true", help="چاپ JSON کامل Laya")
    args = parser.parse_args()

    try:
        raw, source = resolve_raw_text(args)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 1

    return run_analysis(raw, pretty=args.pretty, source=source)


if __name__ == "__main__":
    raise SystemExit(main())