@echo off
cd /d "%~dp0"
echo ====================================
echo   OCR Translator - Starting...
echo ====================================
echo.

python main.py

if errorlevel 1 (
    echo.
    echo ERROR: Failed to run the program
    echo.
    echo Please check:
    echo 1. Python is installed?
    echo 2. Libraries installed? (pip install -r requirements.txt)
    echo 3. Tesseract OCR is installed?
    echo.
    echo NOTE: Run as Administrator for hotkey support!
    echo.
    pause
)
