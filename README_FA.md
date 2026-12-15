# JARVIS MOBIN azimi pour — نسخهٔ ۱۲

این مخزن شامل دو بخش است:

- `Delphi/jarvisv12.dpr` و `Delphi/MainForm.pas`: راه‌انداز گرافیکی نوشته‌شده با Delphi 11.
- `jarvis-v12.py`: هستهٔ فعلی JARVIS که روی GitHub Actions به فایل مستقل `jarvis-core.exe` تبدیل می‌شود.

## نکتهٔ مهم دربارهٔ Python

روی کامپیوتر مقصد نیازی به نصب Python نیست. Python و PyInstaller فقط روی Windows runner موقت GitHub Actions برای ساخت فایل مستقل استفاده می‌شوند. خروجی `jarvis-core.exe` runtime لازم را همراه خود دارد.

## ساخت هسته در GitHub

1. محتویات این بسته را استخراج کن.
2. در مخزن GitHub از `Add file → Upload files` فایل‌های ریشه (`jarvis-v12.py` و `requirements-build.txt`) را بارگذاری کن.
3. فایل Workflow را در مسیر دقیق `.github/workflows/build-jarvis-core.yml` قرار بده. اگر پوشهٔ `.github` در آپلود مرورگر مشکل داشت، در GitHub روی `Add file → Create new file` بزن، مسیر بالا را در کادر نام فایل وارد کن و محتوای فایل `GITHUB_WORKFLOW_COPY.txt` را جای‌گذاری کن.
4. Commit کن.
5. در Actions، workflow با نام `Build JARVIS Core EXE` را اجرا کن.
6. پس از اجرای سبز، از بخش Artifacts فایل `jarvis-core-windows` را دریافت و Extract کن.

## ساخت راه‌انداز Delphi

1. Delphi 11 را باز کن.
2. فایل `Delphi/jarvisv12.dpr` را باز کن؛ فایل `MainForm.pas` باید در همان پوشهٔ `Delphi` باشد.
3. از منوی Project گزینهٔ Build را اجرا کن.
4. خروجی `jarvisv12.exe` را با `jarvis-core.exe` در یک پوشه قرار بده.

## نصب در دسکتاپ

فایل `deploy_to_desktop.bat` را از ریشهٔ پروژه اجرا کن. اگر هر دو EXE در مسیرهای شناخته‌شده باشند، آن‌ها را در این مسیر قرار می‌دهد:

`Desktop\Mobin Azimi Pour\`

## ساختار فایل‌ها

```text
JARVIS_V12_GITHUB_READY/
├── .github/
│   └── workflows/
│       └── build-jarvis-core.yml
├── Delphi/
│   ├── jarvisv12.dpr
│   └── MainForm.pas
├── jarvis-v12.py
├── requirements-build.txt
├── deploy_to_desktop.bat
├── GITHUB_WORKFLOW_COPY.txt
├── GITHUB_UPLOAD_GUIDE_FA.md
└── README_FA.md
```

## وضعیت و محدودیت‌ها

- سورس هسته Python است؛ فایل اجرایی نهایی آن `jarvis-core.exe` خواهد بود.
- پنجرهٔ راه‌انداز Delphi مستقل است، اما برای کارکرد JARVIS باید `jarvis-core.exe` در کنار آن باشد.
- این بسته هنوز به‌معنی کامپایل موفق Delphi نیست؛ Build نهایی باید در Delphi 11 انجام شود.
- این پروژه قابلیت‌هایی را دارد که واقعاً در سورس پیاده‌سازی شده‌اند؛ وجود این بسته به‌تنهایی دانش نامحدود، جست‌وجوی جهانی یا کنترل کامل Android ایجاد نمی‌کند.
