@echo off
:: Check for admin rights
net session >nul 2>&1
if %errorlevel% == 0 (
    :: Already running as admin
    cd /d "%~dp0"
    echo ====================================
    echo   OCR Translator - Starting...
    echo   (Running as Administrator)
    echo ====================================
    echo.
    python main.py
    if errorlevel 1 (
        echo.
        echo ERROR: Failed to run the program
        pause
    )
) else (
    :: Request admin rights
    echo Requesting administrator privileges...
    powershell -Command "Start-Process '%~f0' -Verb RunAs"
)
