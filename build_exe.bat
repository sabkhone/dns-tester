@echo off
cd /d %~dp0
py -3.11 -m pip install pyinstaller
py -3.11 -m PyInstaller --onefile --windowed --uac-admin dns_tester.py
copy /Y dns_list.json dist\dns_list.json
echo.
echo exe ساخته شد: dist\dns_tester.exe
pause
