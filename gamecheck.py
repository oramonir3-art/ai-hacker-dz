from telegram import Update
from telegram.ext import ContextTypes


async def gamecheck(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "🎮 AI Hacker DZ - Game Security Analyzer V2\n\n"
            "أرسل تقرير اختبار مصرح به:\n"
            "/gamecheck missing httponly cookie flag\n\n"
            "التحليل محلي ولا يتصل بخوادم خارجية."
        )
        return

    report = " ".join(context.args).lower()

    checks = [
        {
            "keywords": ["private_key exposed", "password exposed",
                         "secret exposed", "api_key exposed"],
            "title": "تسريب بيانات حساسة",
            "level": "حرج",
            "rank": 4,
            "advice": "إلغاء السر المكشوف وتغييره فوراً ومراجعة صلاحيات الوصول."
        },
        {
            "keywords": ["missing authentication", "no authentication",
                         "unauthorized access"],
            "title": "ضعف المصادقة",
            "level": "عالٍ",
            "rank": 3,
            "advice": "فرض المصادقة والتحقق من صلاحيات كل عملية محمية."
        },
        {
            "keywords": ["access-control-allow-origin: *",
                         "allow-origin: *"],
            "title": "سياسة CORS واسعة",
            "level": "متوسط",
            "rank": 2,
            "advice": "تقييد مصادر CORS إلى النطاقات الموثوقة."
        },
        {
            "keywords": ["missing httponly", "missing secure",
                         "session fixation", "session not expired"],
            "title": "ضعف حماية الجلسات",
            "level": "متوسط",
            "rank": 2,
            "advice": "مراجعة خصائص الكوكيز وتجديد الجلسات وانتهائها."
        },
        {
            "keywords": ["debug=true", "debug mode enabled"],
            "title": "وضع Debug مفعّل",
            "level": "منخفض",
            "rank": 1,
            "advice": "تعطيل وضع Debug في بيئة الإنتاج."
        }
    ]

    findings = []

    for check in checks:
        matched = [
            word for word in check["keywords"]
            if word in report
        ]

        if matched:
            findings.append({
                "title": check["title"],
                "level": check["level"],
                "rank": check["rank"],
                "matched": matched,
                "advice": check["advice"]
            })

    findings.sort(key=lambda item: item["rank"], reverse=True)

    if findings:
        result = []

        for item in findings:
            result.append(
                f"⚠️ {item['title']}\n"
                f"الخطورة: {item['level']}\n"
                f"المؤشر: {', '.join(item['matched'])}\n"
                f"التوصية: {item['advice']}"
            )

        summary = (
            f"عدد المؤشرات المكتشفة: {len(findings)}\n"
            f"أعلى مستوى خطورة: {findings[0]['level']}"
        )

        details = "\n\n".join(result)

    else:
        summary = "لم يتم العثور على مؤشرات معروفة."
        details = "لا توجد كلمات مطابقة في التقرير."

    await update.message.reply_text(
        "🎮 AI Hacker DZ - GameCheck V2\n"
        "🔍 تحليل تقرير أمني\n\n"
        f"{summary}\n\n"
        f"{details}\n\n"
        "ℹ️ تحليل أولي للكلمات فقط، "
        "ولا يثبت وجود ثغرة أو سلامة النظام."
    )
