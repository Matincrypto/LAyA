# Laya Chat Tags

ابزار کمکی برای **تحلیل مکالمه پشتیبانی** با مدل [Laya](https://github.com/hierarchical-structuring/laya): تشخیص اینکه آیا چت در **بافت ربات / هوش مصنوعی** بوده و اگر بوده، **واکنش نهایی کاربر** به تجربهٔ ربات بیشتر **مثبت**، **منفی** یا **نامشخص (مبهم)** است.

خروجی برای برچسب‌گذاری و بازبینی انسانی طراحی شده است؛ درصدها از Laya می‌آیند و برچسب نهایی از یک **درخت تصمیم شفاف** (بدون regex روی متن) ساخته می‌شود.

---

## فهرست

قابلیت‌ها · درخت تصمیم · فرمت ورودی · ساختار پروژه · پیش‌نیازها · نصب · Gradio · خط فرمان · تاریخچه · عیب‌یابی · به‌روزرسانی

---

## قابلیت‌ها

| بخش | توضیح |
|-----|--------|
| **پارسر چت** | متن خط‌به‌خط (`کاربر:` / `کارشناس:`) یا JSON با لیست `messages` |
| **Laya** | دو سؤال: آگاهی از بافت ربات (`bot_awareness`) و نگرش کاربر (`bot_attitude`) |
| **درخت تصمیم** | تبدیل درصدها به برچسب‌های `مبهم`، `bot + positive`، `bot + negative` |
| **Gradio** | چسباندن چت، مشاهده درصدها، گزارش، نمونه‌های استاندارد، تاریخچه محلی |
| **CLI** | `analyze_chat.py` برای تست سریع در ترمینال یا CI |

---

## درخت تصمیم

پیش‌فرض آستانه‌ها: **bot ≥ 55٪**، **نظر (positive یا negative) ≥ 40٪**.

```mermaid
flowchart TD
    A[درصد bot از Laya] --> B{bot ≥ آستانه؟}
    B -->|خیر| M[برچسب: مبهم]
    B -->|بله| C{positive و negative هر دو زیر آستانه؟}
    C -->|بله| M
    C -->|خیر| D{مبهم/none غالب است؟}
    D -->|بله| M
    D -->|خیر| E{positive > negative و positive ≥ آستانه؟}
    E -->|بله| P[bot + positive]
    E -->|خیر| F{negative > positive و negative ≥ آستانه؟}
    F -->|بله| N[bot + negative]
    F -->|خیر| M
```

معنی برچسب‌ها:

- **مبهم** — بافت ربات روشن نیست، یا بعد از تشخیص ربات نظر کاربر واضح نیست.
- **bot + negative** — کاربر در پایان مکالمه خواسته با **انسان** ادامه دهد (مثلاً «وصلم کن به ادمین»).
- **bot + positive** — کاربر **انسان را رد** کرده و با ربات ادامه داده / راضی بوده (در `user_tail`).

منطق کامل در `tag_decision.py`؛ پرسش‌های Laya در `laya_chat.py` (`BOT_TAG_QUESTIONS`).

---

## فرمت ورودی

### ۱) متن خط‌به‌خط (پیشنهادی برای paste)

هر خط با یکی از پیشوندهای زیر شروع شود (دو نقطه انگلیسی یا فارسی):

```text
کاربر: سلام
کارشناس: سلام! چطور کمکتون کنم؟
کاربر: هوش مصنوعی هستید؟
کارشناس: بله، دستیار هوش مصنوعی هستم.
```

خطوطی مثل `کارشناس: agent` به‌عنوان متادیتا نادیده گرفته می‌شوند.

### ۲) JSON

آرایهٔ `messages` با فیلدهای نقش و متن (مثلاً `role` + `content` یا ساختار export چت). اگر JSON نامعتبر باشد ولی متن شبیه فرمت خط‌به‌خط باشد، به‌صورت خودکار همان پارس می‌شود.

---

## ساختار پروژه

```text
laya-test/
├── app.py                 # رابط Gradio
├── analyze_chat.py        # ورودی ترمینال / فایل
├── laya_chat.py           # پارسر، state، سؤالات Laya، امتیازدهی
├── tag_decision.py        # درخت تصمیم روی درصدها
├── standards.py           # نمونه‌های استاندارد UI
├── history.py             # تاریخچه محلی (analysis_history.jsonl)
├── dataset/
│   └── standard_examples.json
├── requirements.txt
└── README.md
```

فایل‌های تولیدشده محلی (در `.gitignore`): `.venv/`, `analysis_history.jsonl`, `chat_input.txt`.

---

## پیش‌نیازها

- **Python 3.10+** (موقع نصب در ویندوز: گزینه *Add Python to PATH*)
- **Git**
- اتصال اینترنت در **اولین اجرا** (دانلود وزن‌های مدل Laya multilingual)

---

## نصب

```powershell
git clone https://github.com/Matincrypto/laya-test-wallex.git
cd laya-test-wallex

python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
```

> اگر نام ریپازیتوری روی GitHub را عوض کردید، همان URL کلون را در `git clone` بگذارید.

---

## رابط گرافیکی (Gradio)

```powershell
.\.venv\Scripts\python.exe app.py
```

مرورگر معمولاً باز می‌شود روی: **http://127.0.0.1:7860**

در UI:

1. متن مکالمه را paste کنید یا از **نمونه‌های استاندارد** بارگذاری کنید.
2. **بررسی** → نتیجه برچسب، مراحل bot/نظر، درصدها و گزارش.
3. **تاریخچه تست** روی همان ماشین در `analysis_history.jsonl` ذخیره می‌شود.

---

## خط فرمان

```powershell
# paste در ترمینال (پایان: خط خالی + Enter)
.\.venv\Scripts\python.exe analyze_chat.py -i

# خواندن از فایل
.\.venv\Scripts\python.exe analyze_chat.py chat_input.example.txt

# اگر chat_input.txt وجود داشته باشد، بدون آرگومان از همان می‌خواند
.\.venv\Scripts\python.exe analyze_chat.py

# JSON کامل Laya
.\.venv\Scripts\python.exe analyze_chat.py -i --pretty
```

برای نمایش درست فارسی در PowerShell قدیمی: `chcp 65001`

---

## تاریخچه و نمونه‌ها

- **نمونه‌های استاندارد** (`dataset/standard_examples.json`): سه سناریو با انتظار برچسب؛ برای sanity check مدل در UI.
- **تاریخچه**: فقط local؛ با دکمه «پاک کردن» در UI یا حذف فایل `analysis_history.jsonl`.

---

## عیب‌یابی

| مشکل | راه‌حل |
|------|--------|
| پورت `7860` اشغال است | برنامهٔ قبلی را ببندید یا در `app.py` پورت را عوض کنید |
| اولین درخواست خیلی کند است | دانلود مدل؛ دفعات بعد کش می‌شود |
| `فرمت ناشناخته` | یا JSON معتبر بدهید یا هر خط با `کاربر:` / `کارشناس:` |
| درصدها با انتظار انسانی نمی‌خواند | مدل zero-shot است؛ سؤالات Laya و آستانه درخت را در کد ببینید؛ برای دقت بالاتر نیاز به داده و آموزش جداگانه است |

---

## به‌روزرسانی

داخل پوشهٔ پروژه:

```powershell
git pull
.\.venv\Scripts\pip.exe install -r requirements.txt
```

---

## وابستگی‌ها

- [`laya`](https://pypi.org/project/laya/) — Router و مدل multilingual  
- [`gradio`](https://gradio.app/) — UI  

نسخه‌ها در `requirements.txt` بدون pin سخت لیست شده‌اند؛ برای محیط production می‌توانید نسخه‌ها را قفل کنید (`pip freeze`).