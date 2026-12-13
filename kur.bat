@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (echo Python 3.10 veya yenisi gerekli. & pause & exit /b 1)
py -c "import tkinter, sqlite3, urllib.request" 2>nul
if errorlevel 1 (echo Python kurulumu tkinter/Tcl-Tk ozelligini icermiyor. & pause & exit /b 1)
py -m pip install -r requirements.txt
if errorlevel 1 (echo Istege bagli arayuz paketleri yuklenemedi. & pause & exit /b 1)
echo Hazir. baslat.bat ile uygulamayi acabilirsin.
pause
