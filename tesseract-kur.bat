@echo off
set "T=%ProgramFiles%\Tesseract-OCR"
if not exist "%T%\tesseract.exe" (
  echo Tesseract kuruluyor...
  winget install -e --id UB-Mannheim.TesseractOCR --accept-package-agreements --accept-source-agreements
)
if not exist "%T%\tesseract.exe" (echo Tesseract kurulamadi, elle kur. & exit /b 1)
if not exist "%T%\tessdata\tur.traineddata" (
  echo Turkce dil dosyasi indiriliyor, yonetici izni istenecek...
  powershell -NoProfile -Command "Start-Process powershell -Verb RunAs -Wait -ArgumentList '-NoProfile -Command Invoke-WebRequest -Uri https://github.com/tesseract-ocr/tessdata_fast/raw/main/tur.traineddata -OutFile ''%T%\tessdata\tur.traineddata'''"
)
