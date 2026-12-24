@echo off
cd /d %~dp0
py -3.11 -m pip install pyinstaller
py -3.11 -m PyInstaller --onefile --windowed --uac-admin dns_tester.py
pause
