
from telegram import Update
from telegram.ext import ContextTypes


async def gamecheck(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "🎮 AI Hacker DZ - Game Security Analyzer\n\n"
            "أرسل تقرير اختبار مصرح به بعد الأمر:\n"
            "/gamecheck missing httponly cookie flag\n\n"
            "التحليل محلي ولا يتصل بخوادم 1xBet."
        )
        return

    report = " ".join(context.args).lower()

    checks = [
        {
            "keywords": ["private_key exposed", "password exposed",
                         "secret exposed", "api_key exposed"],
            "title": "تسريب بيانات حساسة",
            "level": "حرج",
            "advice": "إلغاء السر المكشوف وتغييره فوراً، ومراجعة صلاحيات الوصول."
        },
        {
            "keywords": ["missing authentication",
                         "no authentication", "unauthorized access"],
            "title": "مؤشر ضعف المصادقة",
            "level": "عالٍ",
            "advice": "التحقق من فرض المصادقة على كل العمليات المحمية."
        },
        {
            "keywords": ["access-control-allow-origin: *",
                         "allow-origin: *"],
            "title": "سياسة CORS واسعة",
            "level": "متوسط",
            "advice": "تقييد مصادر CORS إلى النطاقات الموثوقة."
        },
        {
            "keywords": ["missing httponly", "missing secure",
                         "session fixation", "session not expired"],
            "title": "مؤشر ضعف حماية الجلسات",
            "level": "متوسط",
            "advice": "مراجعة خصائص الكوكيز وتجديد الجلسات وانتهائها."
        },
        {
            "keywords": ["debug=true", "debug mode enabled"],
            "title": "وضع Debug مفعّل",
            "level": "منخفض",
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
            findings.append(
                f"⚠️ {check['title']}\n"
                f"الخطورة: {check['level']}\n"
                f"المؤشر: {', '.join(matched)}\n"
                f"التوصية: {check['advice']}"
            )

    if findings:
        result = "\n\n".join(findings)
        status = f"عدد المؤشرات: {len(findings)}"
    else:
        result = "لم يتم العثور على المؤشرات المعروفة في النص."
        status = "لا توجد مؤشرات مطابقة."

    await update.message.reply_text(
        "🎮 AI Hacker DZ\n"
        "🔍 تحليل تقرير أمني لألعاب 1xBet\n\n"
        f"{status}\n\n"
        f"{result}\n\n"
        "ℹ️ هذا تحليل أولي للكلمات فقط، "
        "ولا يثبت وجود ثغرة أو سلامة اللعبة."
    )
