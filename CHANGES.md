# تغییرات (نسخه‌ی اصلاح‌شده‌ی Bookly)

## باگ‌های جدی
1. **روز هفته**: بک‌اند حالا `0=شنبه … 6=جمعه` رو مثل فرانت می‌فهمه (`to_app_weekday` در `availability.py`).
2. **پرداخت**: برای رزرو پرداخت‌شده `409` برمی‌گرده؛ نوتیفیکیشن «پرداخت موفق» به callback موفق منتقل شد؛ ردیف رزرو هنگام ساخت پرداخت قفل می‌شه؛ callback با `FOR UPDATE` اجرا می‌شه تا callback تکراری پرداخت موفق رو به failed تبدیل نکنه.
3. **فعال‌شدن بیزینس**: متغیر `BUSINESS_AUTO_APPROVE` (پیش‌فرض `true`). با `false` بیزینس‌ها تا تأیید دستی `pending` می‌مونن.
4. **انقضای رزرو**: `bookings/expiry.py`. رزرو پرداخت‌نشده بعد از ۳۰ دقیقه و رزرو با پرداخت نیمه‌کاره بعد از ۱۲۰ دقیقه آزاد می‌شه (lazy، بدون scheduler).
5. **تخصیص‌ها**: سرویس↔کارمند، کارمند↔شعبه، شعبه↔سرویس حالا در availability اعمال می‌شن. لیست خالی = بدون محدودیت. endpointهای جدید: `PUT/GET /api/business/services/{id}/employees`, `/employees/{id}/branches`, `/branches/{id}/services`.
6. **راه‌اندازی**: `requirements.txt`، `.env.example`، `README.md`؛ همه‌ی تنظیمات (JWT، زیبال، CORS) فقط از `config.py` خونده می‌شن (قبلاً `os.getenv` مقدارهای `.env` رو نمی‌دید).

## مشکلات متوسط
- PATCH با `null` برای فیلدهای اجباری → `422` (قبلاً `500`)؛ timezone، طول رشته‌ها، مختصات و مبلغ/مدت اعتبارسنجی می‌شن.
- ساعت کاری: چند بازه در یک روز (استراحت ظهر)، جلوگیری از هم‌پوشانی، `PUT` برای جایگزینی کامل، و unique constraint + مایگریشن حذف تکراری‌ها. فرانت حالا یک `PUT` می‌فرسته (قبلاً هر ذخیره ردیف تکراری می‌ساخت).
- `create_booking` خطاهای `ValueError`/timezone رو به `400` تبدیل می‌کنه؛ خطاهای availability لاگ می‌شن.
- نام کاربر حداکثر ۱۲۰ کاراکتر (هم‌اندازه‌ی ستون دیتابیس).
- endpointهای public: UUID نامعتبر → `422`، escape کاراکترهای `%` و `_` در جستجو، شعبه/بیزینس غیرفعال دیده نمی‌شن، `GET /api/public/branches/{id}/employees?service_id=` فقط کارمندان واجد شرایط رو برمی‌گردونه.
- گزارش درآمد روزانه بر اساس روز **محلی** بیزینس (قبلاً UTC).
- فرانت: یک فایل `src/config.ts` برای آدرس API (هر دو متغیر `VITE_API_URL` و `VITE_API_BASE_URL` پشتیبانی می‌شن)؛ تابع `login` در `api/client.ts` حالا `identifier` می‌فرسته.

## ریزه‌کاری‌ها
- rate limit روی login/register، حداقل فاصله تا رزرو (۱۵ دقیقه) و سقف ۹۰ روز آینده (قابل تنظیم)، یکسان‌سازی زمان پاسخ برای کاربر ناموجود.
- پاک‌سازی `main.py`، حذف `.pyc`ها و `build-errors.txt`، ثبت همه‌ی مدل‌ها در `model_registry`.

## بعد از گرفتن این نسخه
```bash
cd backend
pip install -r requirements.txt
# JWT_SECRET_KEY و DATABASE_URL رو توی backend/.env بذار (نمونه: .env.example)
alembic upgrade head
pytest
git rm -r --cached -q . && git add .      # یا فقط: git rm -r --cached backend/app/**/__pycache__
```
- بیزینس‌هایی که قبلاً ثبت شدن و `pending` هستن: `UPDATE businesses SET status='active' WHERE status='pending';`
- یک بار ساعت کاری هر شعبه رو از داشبورد ذخیره کن تا ردیف‌های هم‌پوشان قدیمی جایگزین بشن.

## چیزهایی که عمداً انجام نشد
- سه مایگریشن خالی payments حذف نشد (اگه دیتابیس کسی روی اون‌ها مونده باشه، حذفشون خرابش می‌کنه).
- UI مدیریت تخصیص‌ها در فرانت ساخته نشد؛ فقط API آماده‌ست.
- rate limit در حافظه‌ی همون پروسه‌ست (برای چند worker باید Redis بذاری).
