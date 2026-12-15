import os
import httpx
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
