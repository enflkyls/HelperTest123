@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python bulunamadi, kuruluyor...
  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
  echo Python kuruldu. Bu pencereyi kapatip kur.bat dosyasini tekrar calistir.
  pause
  exit /b
)
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
if errorlevel 1 (echo Paket kurulumu basarisiz. & pause & exit /b 1)
call tesseract-kur.bat
echo Kurulum bitti. baslat.bat ile acabilirsin.
pause
