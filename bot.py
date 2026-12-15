


import os
import re
import ipaddress
from urllib.parse import urlparse
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")

SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "is.gd",
    "ow.ly", "cutt.ly", "shorturl.at"
}

SUSPICIOUS_WORDS = {
    "login", "verify", "wallet", "password",
    "free-gift", "secure-account", "claim-prize"
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🛡️ مرحباً بك في AI Hacker DZ\n\n"
        "/analyze رابط - تحليل الرابط\n"
        "/scan رابط - فحص حماية الموقع\n"
        "/help - المساعدة"
    )

async def analyze(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "أرسل الرابط هكذا:\n/analyze https://example.com"
        )
        return

    raw = context.args[0]
    url = raw if "://" in raw else "https://" + raw

    try:
        parsed = urlparse(url)
        host = parsed.hostname

        if parsed.scheme not in ("http", "https") or not host:
            raise ValueError()

        if parsed.username or parsed.password:
            raise ValueError()

    except Exception:
        await update.message.reply_text("❌ الرابط غير صالح.")
        return

    risks = []
    score = 0

    if parsed.scheme != "https":
        risks.append("الاتصال لا يستخدم HTTPS")
        score += 2

    try:
        ipaddress.ip_address(host)
        risks.append("الرابط يستخدم عنوان IP مباشرة")
        score += 2
    except ValueError:
        pass

    domain = host.lower().rstrip(".")

    if domain in SHORTENERS:
        risks.append("الرابط يستخدم خدمة اختصار")
        score += 2

    if len(domain.split(".")) > 4:
        risks.append("اسم النطاق يحتوي على مستويات كثيرة")
        score += 1

    if re.search(r"xn--", domain):
        risks.append("اسم النطاق يحتوي على أحرف دولية مشفرة")
        score += 1

    for word in SUSPICIOUS_WORDS:
        if word in (domain + parsed.path).lower():
            risks.append("كلمة قد ترتبط بمحاولات تصيد: " + word)
            score += 1

    if score >= 4:
        level = "🔴 مرتفع"
    elif score >= 2:
        level = "🟠 متوسط"
    else:
        level = "🟢 منخفض"

    report = (
        "🛡️ AI-Hacker-DZ\n"
        "تقرير تحليل الرابط\n\n"
        f"الرابط: {url}\n"
        f"النطاق: {host}\n"
        f"التقييم: {level}\n\n"
    )

    if risks:
        report += "⚠️ المؤشرات المكتشفة:\n"
        report += "\n".join("• " + r for r in risks)
    else:
        report += "لم نعثر على مؤشرات مريبة ضمن الفحوصات البسيطة."

    report += (
        "\n\nملاحظة: هذا تحليل أولي وليس فحصاً "
        "لقاعدة بيانات التهديدات. لا تعتبر الرابط آمناً بشكل مؤكد."
    )

    await update.message.reply_text(report)

async def scan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ميزة فحص ترويسات المواقع موجودة في النسخة السابقة. "
        "يمكننا إعادة دمجها بعد اختبار التحليل الجديد."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "/start - البداية\n"
        "/analyze - تحليل رابط\n"
        "/scan - فحص الموقع\n"
        "/help - المساعدة"
    )

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN غير مضبوط")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("analyze", analyze))
    app.add_handler(CommandHandler("scan", scan))
    app.add_handler(CommandHandler("help", help_command))
    app.run_polling()

if __name__ == "__main__":
    main()
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🛡️ مرحباً بك في AI Hacker DZ\n"
        "بوت تحليل أمن المواقع المصرح بفحصها.\n\n"
        "/scan رابط الموقع\n"
        "/help المساعدة"
    )

async def scan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("أرسل الرابط هكذا:\n/scan https://example.com")
        return

    url = context.args[0]

    if not url.startswith("https://"):
        await update.message.reply_text("يرجى استعمال رابط HTTPS.")
        return

    try:
        async with httpx.AsyncClient(
            timeout=10,
            follow_redirects=False,
            trust_env=False
        ) as client:
            response = await client.get(url)

        headers = response.headers
        checks = {
            "HSTS": "strict-transport-security",
            "Content Security Policy": "content-security-policy",
            "X-Frame-Options": "x-frame-options",
            "X-Content-Type-Options": "x-content-type-options"
        }

        report = "🛡️ تقرير الفحص الأولي\n\n"
        report += f"الرابط: {url}\n"
        report += f"HTTP Status: {response.status_code}\n\n"

        for name, header in checks.items():
            status = "موجود ✅" if header in headers else "غير موجود ⚠️"
            report += f"{name}: {status}\n"

        await update.message.reply_text(report)

    except Exception:
        await update.message.reply_text("تعذر إتمام الفحص. تحقق من الرابط.")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "هذا البوت يجري فحصاً أولياً لإعدادات حماية المواقع.\n"
        "استعمله فقط على المواقع التي تملكها أو لديك تصريح بفحصها."
    )

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN غير مضبوط")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("scan", scan))
    app.add_handler(CommandHandler("help", help_command))
    app.run_polling()

if __name__ == "__main__":    main()
