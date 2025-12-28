@echo off
cd /d "%~dp0"
echo ====================================
echo   Installing Dependencies
echo ====================================
echo.

echo Checking Python installation...
python --version
if errorlevel 1 (
    echo.
    echo ERROR: Python not found!
    echo Please install Python from python.org
    pause
    exit /b
)

echo.
echo Python found!
echo.

echo Installing Python libraries...
echo.
pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo ERROR: Installation failed
    pause
    exit /b
)

echo.
echo ====================================
echo Installation successful!
echo ====================================
echo.
echo IMPORTANT REMINDER:
echo You must also install Tesseract OCR:
echo Download from: https://github.com/UB-Mannheim/tesseract/wiki
echo.
pause
