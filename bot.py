from pinned_transport import PinnedHTTPTransport
from gamecheck import gamecheck
import os
import re
import socket
import ipaddress
import httpx
from urllib.parse import urlsplit, urljoin, parse_qsl, unquote
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🛡️ مرحباً بك في AI Hacker DZ\n"
        "بوت تحليل أمن المواقع والروابط.\n\n"
        "/scan رابط الموقع - فحص الحماية\n"
        "/analyze رابط - تحليل الرابط\n"
        "/help - المساعدة"
    )

async def analyze(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "أرسل الرابط هكذا:\n/analyze https://example.com"
        )
        return

    url = context.args[0].strip()

    try:
        parsed = urlsplit(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError

        if parsed.username or parsed.password:
            raise ValueError

        host = parsed.hostname.encode("idna").decode("ascii").lower()
    except (ValueError, UnicodeError):
        await update.message.reply_text("❌ الرابط غير صالح.")
        return

    risks = []

    if parsed.scheme != "https":
        risks.append("الرابط لا يستعمل HTTPS")

    try:
        ipaddress.ip_address(host)
        risks.append("الرابط يستعمل عنوان IP مباشر")
    except ValueError:
        pass

    if "xn--" in host:
        risks.append("النطاق يحتوي على Punycode")

    shorteners = [
        "bit.ly", "tinyurl.com", "t.co",
        "goo.gl", "is.gd", "ow.ly", "cutt.ly"
    ]

    if any(host == item or host.endswith("." + item) for item in shorteners):
        risks.append("الرابط يستعمل خدمة اختصار")

    if len(host.split(".")) > 4:
        risks.append("عدد النطاقات الفرعية مرتفع")

    suspicious = [
        "login", "verify", "wallet", "password",
        "free-gift", "secure-account", "claim-prize",
        "signin", "banking", "confirm"
    ]

    if any(word in url.lower() for word in suspicious):
        risks.append("الرابط يحتوي على كلمات تستعمل أحياناً في التصيّد")

    query = parse_qsl(parsed.query, keep_blank_values=True)

    redirect_keys = {
        "url", "redirect", "redirect_url", "return",
        "returnurl", "next", "target", "continue"
    }

    redirect_found = []
    redirect_details = []

    for key, value in query:
        if key.lower() not in redirect_keys or not value:
            continue

        candidate = value.strip()
        for _ in range(2):
            decoded = unquote(candidate)
            if decoded == candidate:
                break
            candidate = decoded

        redirect_found.append(candidate[:150])

        target = urlsplit(candidate)
        target_host = target.hostname

        if not target_host and candidate.startswith("//"):
            target_host = urlsplit("https:" + candidate).hostname

        if target_host:
            try:
                target_host = target_host.encode("idna").decode("ascii").lower()
                notes = []

                if target.scheme and target.scheme.lower() != "https":
                    notes.append("وجهة التحويل لا تستعمل HTTPS")

                try:
                    ipaddress.ip_address(target_host)
                    notes.append("وجهة التحويل تستعمل عنوان IP")
                except ValueError:
                    pass

                if "xn--" in target_host:
                    notes.append("وجهة التحويل تحتوي على Punycode")

                detail = target_host
                if notes:
                    detail += ": " + "، ".join(notes)
                else:
                    detail += ": لم تظهر مؤشرات اشتباه في الفحص الساكن"

                redirect_details.append(detail)
            except (ValueError, UnicodeError):
                redirect_details.append("تعذّر تحليل نطاق وجهة التحويل")

    if redirect_found:
        risks.append("الرابط يحتوي على معامل تحويل محتمل")
    if len(risks) >= 3:
        level = "مرتفع 🔴"
    elif risks:
        level = "متوسط 🟠"
    else:
        level = "منخفض مبدئياً 🟢"

    report = "🔎 تقرير تحليل الرابط\n\n"
    report += f"النطاق: {host}\n"
    report += f"HTTPS: {'نعم ✅' if parsed.scheme == 'https' else 'لا ⚠️'}\n"
    report += f"مستوى الاشتباه: {level}\n\n"

    if risks:
        report += "الملاحظات:\n"
        for item in risks:
            report += f"⚠️ {item}\n"
    else:
        report += "لم تظهر مؤشرات اشتباه بسيطة في هذا التحليل.\n"

    if redirect_found:
        report += "\nوجهة تحويل محتملة مذكورة في الرابط:\n"
        for item in redirect_found[:3]:
            report += f"• {item}\n"

    if redirect_details:
        report += "\nملاحظات حول النطاق الداخلي:\n"
        for item in redirect_details[:3]:
            report += f"⚠️ {item}\n"

    report += (
        "\nملاحظة: هذا تحليل ساكن للرابط فقط؛ "
        "لم يتم فتح الموقع أو التحقق من وجهة التحويل. "
        "النتيجة ليست ضماناً للأمان."
    )

    await update.message.reply_text(report)

async def scan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "أرسل الرابط هكذا:\n/scan https://example.com"
        )
        return

    url = context.args[0].strip()
    try:
        parsed = urlsplit(url)
        if parsed.scheme.lower() != "https" or not parsed.hostname:
            raise ValueError("Invalid HTTPS URL")

        if parsed.username or parsed.password:
            raise ValueError("Credentials are not allowed")

        if parsed.port not in (None, 443):
            raise ValueError("Only port 443 is allowed")

        host = parsed.hostname.encode("idna").decode("ascii").lower()
        addresses = socket.getaddrinfo(
            host, 443, type=socket.SOCK_STREAM
        )

        ips = list({
            str(ipaddress.ip_address(item[4][0]))
            for item in addresses
        })

        if not ips or any(
            not ipaddress.ip_address(ip).is_global for ip in ips
        ):
            await update.message.reply_text(
                "❌ تم رفض الفحص: العنوان ليس عاماً وآمناً."
            )
            return

        selected_ip = ips[0]

        transport = PinnedHTTPTransport(host, selected_ip)

        async with httpx.AsyncClient(
            transport=transport,
            follow_redirects=False,
            trust_env=False,
            timeout=10
        ) as client:
            async with client.stream("HEAD", url) as response:
                headers = response.headers
                checks = {
                    "HSTS": "strict-transport-security",
                    "CSP": "content-security-policy",
                    "X-Frame-Options": "x-frame-options",
                    "X-Content-Type-Options": "x-content-type-options"
                }

                report = "🛡️ تقرير الفحص الأولي\n\n"
                report += f"النطاق: {host}\n"
                report += f"IP: {selected_ip}\n"
                report += f"HTTP: {response.status_code}\n"
                report += "TLS: تم التحقق من الشهادة ✅\n\n"

                for name, header in checks.items():
                    status = (
                        "موجود ✅" if header in headers
                        else "غير موجود ⚠️"
                    )
                    report += f"{name}: {status}\n"

                await update.message.reply_text(report)

    except ValueError:
        await update.message.reply_text(
            "❌ الرابط غير صالح أو المنفذ غير مسموح."
        )
    except Exception:
        await update.message.reply_text(
            "تعذر إتمام الفحص. تحقق من الرابط وحاول لاحقاً."
        )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🛡️ AI Hacker DZ\n\n"
        "/scan - فحص ترويسات حماية الموقع\n"
        "/analyze - تحليل أولي للرابط\n\n"
        "استعمل الفحص فقط على المواقع التي تملكها "
        "أو لديك تصريح بفحصها."
    )

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN غير مضبوط")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("scan", scan))
    app.add_handler(CommandHandler("analyze", analyze))
    #
    app.add_handler(CommandHandler("gamecheck", gamecheck))
    app.add_handler(CommandHandler("help", help_command))
    app.run_polling()

if __name__ == "__main__":
    main()
