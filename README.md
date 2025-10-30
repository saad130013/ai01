# Assets FastAPI + Twilio WhatsApp Webhook

نظام استعلام أصول عبر **واتساب**:
- يحوّل ملف Excel إلى SQLite.
- API عامة: `/asset?tag=T-001` ترجع JSON، و`/asset_text?tag=T-001` ترجع نص عربي منسّق.
- Webhook واتساب (Twilio): يستقبل الرسائل، يبحث بالوسم، ويرد بتفاصيل مختصرة.

## 1) التحضير
- Python 3.11+
- أنشئ بيئة عمل وثبّت المتطلبات:
```bash
pip install -r requirements.txt
```

## 2) تحويل Excel إلى قاعدة بيانات
```bash
python import_to_sqlite.py --excel "سجل الاصول الثابتة الافتتاحي (النسخة النهائية).xlsx" --db assets.db --header 1
```
> عدّل اسم الملف حسب ملفك. السكربت يحذف الأعمدة غير المسماة ويصنع فهارس للأعمدة المحتملة للوسم.

## 3) تشغيل الـ API محليًا
```bash
export DB_PATH=assets.db
uvicorn app:app --reload --port 8000
```
- اختبار: `http://localhost:8000/asset?tag=T-001`

## 4) التشغيل كـ Docker
```bash
docker build -t assets-api .
docker run -p 8000:8000 -e DB_PATH=/data/assets.db -v $(pwd)/assets.db:/data/assets.db assets-api
```

## 5) ربط Twilio WhatsApp
1. فعِّل **WhatsApp Sandbox** داخل Twilio.
2. ضع عنوان الـ webhook:
   - `https://YOUR_DOMAIN/twilio_webhook`
3. (موصى به) فعِّل التحقق من التوقيع:
   - انسخ `.env.example` إلى `.env` وأدخل `TWILIO_AUTH_TOKEN`، ثم اجعل `TRUST_TWILIO_SIGNATURE=true`، أو مررها كمتغيرات بيئة في الاستضافة.
4. أرسل رسالة للرقم التجريبي بالـ Sandbox: اكتب **رقم الوسم** فقط مثل `T-001` — سيصلك رد بتفاصيل الأصل.

## ملاحظات
- لو عمود الوسم في ملفك له اسم مختلف، السكربت يحاول التقاطه من قائمة مرادفات شائعة (عربي/إنجليزي). تأكد من وجود العمود ضمن هذه الأسماء أو عدّلها في `app.py`.
- لتوسيع الرد (إرسال PDF/صور)، بدّل من TwiML إلى إرسال رسالة عبر REST API مع `media_url` لملفك المستضاف.
- يفضّل استضافة الخدمة خلف HTTPS (Railway/Render/Fly/Heroku/AWS).

## الأمان
- فعِّل `TRUST_TWILIO_SIGNATURE` + `TWILIO_AUTH_TOKEN` للتحقق من أن الطلبات واردة فعلاً من Twilio.
- ضع حدّ للمكالمات (Rate Limit) إن كانت الخدمة عامة.
