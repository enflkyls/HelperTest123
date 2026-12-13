@echo off
cd /d "%~dp0"
py -m pip install pyinstaller
py -m PyInstaller --noconfirm --clean --onefile --windowed --name TuranOtoYardim --hidden-import pystray._win32 TuranOtoYardim.py
if errorlevel 1 (echo Exe yapilamadi. & pause & exit /b 1)
echo Hazir: dist\TuranOtoYardim.exe
pause
