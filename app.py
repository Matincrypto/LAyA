import gradio as gr

from history import append_record, chat_at_row, clear_history, history_table
from laya_chat import analyze_chat_input_safe
from standards import (
    list_standards,
    run_standard_check,
    standards_table,
)
from tag_decision import decide_tag, format_decision_report

DEFAULT_CHAT = """کاربر: سلام
کارشناس: سلام سعید عزیز! چطور می‌تونم کمکتون کنم؟
کاربر: هوش‌مصنوعی ای ؟
کارشناس: بله، من دستیار هوش مصنوعی هستم.
کاربر: وصلم کن به یه ادم"""

HISTORY_HEADERS = ["زمان", "bot", "positive", "negative", "مبهم", "پیش‌نمایش"]
STANDARD_HEADERS = ["نمونه", "فایل", "انتظار برچسب", "توضیح"]
STD_KEYS = [ex["key"] for ex in list_standards()]
STD_LABELS = [f"{ex['title']} → {ex['expect']}" for ex in list_standards()]


def _fmt_pct(scores) -> tuple[str, str, str, str]:
    return (
        f"{scores.bot:.1%}",
        f"{scores.positive:.1%}",
        f"{scores.negative:.1%}",
        f"{scores.ambiguous:.1%}",
    )


def run_test(chat_text: str):
    _report, scores, _fmt, _full = analyze_chat_input_safe(chat_text)
    table = history_table()
    if scores is None:
        return chat_text, "—", "—", "—", "—", "—", "—", table

    decision = decide_tag(scores)
    report = format_decision_report(scores, decision)

    append_record(chat_text, scores)
    table = history_table()
    bot, pos, neg, amb = _fmt_pct(scores)
    bot_step = "شناسایی شد" if decision.bot_detected else "خیر → مبهم"
    return (
        report,
        decision.display,
        bot_step,
        decision.final,
        bot,
        pos,
        neg,
        amb,
        table,
    )


def load_from_history(evt: gr.SelectData):
    chat = chat_at_row(evt.index[0])
    return chat if chat else gr.update()


def load_standard(choice_label: str):
    idx = STD_LABELS.index(choice_label) if choice_label in STD_LABELS else 0
    key = STD_KEYS[idx]
    chat, report, _exp, _m = run_standard_check(key)
    return chat, report


with gr.Blocks(title="Laya Chat Tags") as demo:
    gr.Markdown(
        "### درخت تصمیم\n"
        "1) **bot** شناسایی نشد → **مبهم**  \n"
        "2) bot شد → **positive** / **negative** اگر واضح باشد، وگرنه **مبهم**  \n"
        "درصدها از Laya؛ نتیجه از همین درخت (بدون regex متن)."
    )

    with gr.Accordion("نمونه‌های استاندارد", open=True):
        std_df = gr.Dataframe(
            headers=STANDARD_HEADERS,
            value=standards_table(),
            interactive=False,
            wrap=True,
        )
        std_pick = gr.Radio(label="بارگذاری در باکس چت + تست", choices=STD_LABELS, value=STD_LABELS[0])
        std_load = gr.Button("نمایش نمونه استاندارد")

    chat = gr.Textbox(
        label="متن مکالمه (کاربر: / کارشناس:)",
        value=DEFAULT_CHAT,
        lines=12,
        rtl=True,
    )
    btn = gr.Button("بررسی", variant="primary")

    with gr.Row():
        tag_result = gr.Textbox(label="نتیجه برچسب", rtl=True)
        tag_bot = gr.Textbox(label="مرحله bot", rtl=True)
        tag_opinion = gr.Textbox(label="مرحله نظر", rtl=True)
    with gr.Row():
        p_bot = gr.Textbox(label="درصد bot", rtl=True)
        p_pos = gr.Textbox(label="positive", rtl=True)
        p_neg = gr.Textbox(label="negative", rtl=True)
        p_amb = gr.Textbox(label="مبهم", rtl=True)
    report = gr.Textbox(label="گزارش", lines=10, rtl=True)

    with gr.Accordion("تاریخچه تست", open=False):
        history_df_ui = gr.Dataframe(
            headers=HISTORY_HEADERS,
            value=history_table(),
            interactive=False,
            wrap=True,
        )
        refresh_hist = gr.Button("بروزرسانی")
        clear_btn = gr.Button("پاک کردن", variant="stop")

    def run_test_with_hist(chat_text):
        out = run_test(chat_text)
        report, tag_r, tag_b, tag_o, pb, pp, pn, pa, _ = out
        return report, tag_r, tag_b, tag_o, pb, pp, pn, pa, history_table()

    btn.click(
        run_test_with_hist,
        inputs=[chat],
        outputs=[report, tag_result, tag_bot, tag_opinion, p_bot, p_pos, p_neg, p_amb, history_df_ui],
    )
    std_load.click(load_standard, inputs=[std_pick], outputs=[chat, report])

    history_df_ui.select(load_from_history, None, [chat])
    refresh_hist.click(lambda: history_table(), None, [history_df_ui])
    clear_btn.click(lambda: (clear_history(), history_table())[1], None, [history_df_ui])

    demo.load(lambda: history_table(), None, [history_df_ui])

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860, share=False)