# ترجمه‌گر لحظه‌ای متن صفحه | Real-time Screen OCR Translator

## 📖 توضیحات | Description

### فارسی
این نرم‌افزار به صورت لحظه‌ای متن انگلیسی روی صفحه را شناسایی کرده و به فارسی ترجمه می‌کند. مناسب برای بازی‌ها، نرم‌افزارهای فاقد زبان فارسی و هر متن روی صفحه مانیتور.

**ویژگی‌های اصلی:**
- ✅ انتخاب آسان ناحیه مورد نظر با موس
- ✅ ترجمه خودکار و لحظه‌ای با Google Translate (بدون نیاز به API Key)
- ✅ تنظیم کامل سرعت بروزرسانی (Refresh Rate)
- ✅ تنظیمات کامل ظاهری (رنگ، شفافیت، اندازه فونت)
- ✅ کلید میانبر (Hotkey) قابل شخصی‌سازی (پیش‌فرض: F8)

---

## 🚀 نصب و راه‌اندازی | Installation & Setup

### روش ۱: استفاده از فایل اجرایی (توصیه شده) | Method 1: Executable (Recommended)

1. به پوشه `dist` بروید و فایل `OCR_Translator_V3.exe` را دانلود کنید.
2. مطمئن شوید **Tesseract OCR** روی سیستم شما نصب است.
3. اگر نمی‌خواهید تسرکت را نصب کنید، کافیست پوشه `Tesseract-OCR` را در کنار فایل `.exe` قرار دهید.

### روش ۲: اجرای با پایتون | Method 2: Python Script

#### ۱. پیش‌نیازها | Prerequisites
- **Python 3.8+**
- **Tesseract OCR**: دانلود از [Tesseract GitHub](https://github.com/UB-Mannheim/tesseract/wiki)

#### ۲. نصب کتابخانه‌ها | Install Libraries
```bash
pip install -r requirements.txt
```

#### ۳. اجرا | Run
```bash
python main.py
```

---

## 🎮 نحوه استفاده | How to Use

1. **انتخاب ناحیه | Select Region**: روی دکمه کلیک کرده و با موس ناحیه مورد نظر (مثلاً محل زیرنویس بازی) را بکشید.
2. **شروع ترجمه | Start Translation**: روی دکمه شروع کلیک کنید یا کلید میانبر (**F8**) را بزنید.
3. **تنظیمات | Settings**: از دکمه تنظیمات برای تغییر رنگ، شفافیت و اندازه متن استفاده کنید.
4. **توقف | Stop**: برای اتمام کار، دوباره F8 را بزنید یا روی توقف کلیک کنید.

---

## 📦 ساختار پروژه | Project Structure

```
OCR EN TO PER Translate/
├── main.py              # کد اصلی برنامه | Main application
├── config.json          # ذخیره تنظیمات کاربر | Saved settings
├── requirements.txt     # کتابخانه‌های مورد نیاز | Dependencies
├── .gitignore           # فایل‌های نادیده گرفته شده در گیت | Git ignore
├── INPAINTING_IMPLEMENTATION_PLAN.txt # طرح توسعه آینده
└── README.md            # راهنما | Documentation
```

---

## 🔧 وابستگی‌های فنی | Technical Dependencies

- **pytesseract**: استخراج متن از تصویر
- **arabic-reshaper & python-bidi**: نمایش صحیح متون راست‌چین
- **deep-translator**: ترجمه رایگان و پایدار
- **mss**: تصویربرداری سریع از صفحه
- **Pillow**: پردازش تصویر
- **pynput**: مدیریت کلیدهای میانبر سیستمی

---

## 📄 مجوز و مشارکت | License & Contributing

این پروژه رایگان و متن‌باز است. برای گزارش مشکلات یا پیشنهادات، از بخش Issues در گیت‌هاب استفاده کنید.

---
**ساخته شده با ❤️ برای کاربران فارسی زبان**