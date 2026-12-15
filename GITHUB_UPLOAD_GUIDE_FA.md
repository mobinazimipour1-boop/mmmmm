# راهنمای آپلود بدون خطای پوشه در GitHub

## نکتهٔ مهم
فایل ZIP را مستقیماً به‌عنوان سورس کد در GitHub آپلود نکن. ابتدا ZIP را در ویندوز Extract کن. همچنین فایل‌ها را داخل یک پوشهٔ اضافی با نام `JARVIS_V12_GITHUB_READY` قرار نده؛ محتویات داخل آن باید در ریشهٔ مخزن قرار بگیرند.

## روش پیشنهادی (بدون Drag کردن پوشه‌ها)

### ۱) فایل‌های ریشه
در مخزن GitHub روی `Add file → Upload files` بزن و فقط این دو فایل را انتخاب کن:
- `jarvis-v12.py`
- `requirements-build.txt`

بعد `Commit changes` را بزن.

### ۲) فایل‌های Delphi
دوباره `Add file → Upload files` را بزن و این دو فایل را از داخل پوشهٔ `Delphi` انتخاب کن:
- `jarvisv12.dpr`
- `MainForm.pas`

در قسمت مقصد، فایل‌ها را در مسیرهای زیر قرار بده:
- `Delphi/jarvisv12.dpr`
- `Delphi/MainForm.pas`

اگر آپلودگر مسیر پوشه را حفظ نکرد، از `Add file → Create new file` استفاده کن و نام فایل را `Delphi/jarvisv12.dpr` وارد کن؛ محتوای فایل محلی را باز و کپی کن. همین کار را برای `Delphi/MainForm.pas` تکرار کن.

### ۳) Workflow
در مخزن روی `Add file → Create new file` بزن.
در کادر نام فایل دقیقاً بنویس:
`.github/workflows/build-jarvis-core.yml`

محتوای `GITHUB_WORKFLOW_COPY.txt` را در ویرایشگر GitHub جای‌گذاری و Commit کن.

### ۴) ساخت فایل EXE
به تب Actions برو، `Build JARVIS Core EXE` را انتخاب کن و `Run workflow` را اجرا کن. پس از موفقیت، Artifact با نام `jarvis-core-windows` ظاهر می‌شود.

## اگر پیام «Something went wrong, and we can't process that file» دیدی
- فایل ZIP را انتخاب نکن؛ باید Extract شده باشد.
- چند فایل را در نوبت‌های کوچک‌تر آپلود کن.
- اگر اینترنت ناپایدار است، صفحه را تازه‌سازی کن و وضعیت Commit را در تب Code بررسی کن تا فایل دوبار یا نیمه‌کاره ثبت نشود.
- پوشهٔ `.github` را می‌توان با روش `Create new file` ساخت؛ لازم نیست پوشهٔ مخفی را Drag کنی.
