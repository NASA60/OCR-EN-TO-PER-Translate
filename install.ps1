# PowerShell Installation Script with Persian Support
# Run with: powershell -ExecutionPolicy Bypass -File install.ps1

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host "====================================" -ForegroundColor Cyan
Write-Host "  نصب وابستگی‌ها | Installing Dependencies" -ForegroundColor Cyan
Write-Host "====================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "بررسی Python... | Checking Python..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ Python یافت شد: $pythonVersion" -ForegroundColor Green
    Write-Host "✅ Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python یافت نشد!" -ForegroundColor Red
    Write-Host "❌ Python not found!" -ForegroundColor Red
    Write-Host "لطفا Python را از python.org نصب کنید" -ForegroundColor Yellow
    Write-Host "Please install Python from python.org" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit
}

Write-Host ""
Write-Host "در حال نصب کتابخانه‌ها..." -ForegroundColor Yellow
Write-Host "Installing libraries..." -ForegroundColor Yellow
Write-Host ""

pip install -r requirements.txt

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "====================================" -ForegroundColor Green
    Write-Host "✅ نصب با موفقیت انجام شد!" -ForegroundColor Green
    Write-Host "✅ Installation successful!" -ForegroundColor Green
    Write-Host "====================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "یادآوری مهم | Important reminder:" -ForegroundColor Yellow
    Write-Host "Tesseract OCR را نیز باید نصب کنید:" -ForegroundColor Cyan
    Write-Host "You must also install Tesseract OCR:" -ForegroundColor Cyan
    Write-Host "https://github.com/UB-Mannheim/tesseract/wiki" -ForegroundColor White
} else {
    Write-Host ""
    Write-Host "❌ خطا در نصب!" -ForegroundColor Red
    Write-Host "❌ Installation error!" -ForegroundColor Red
}

Write-Host ""
Read-Host "Press Enter to exit"
