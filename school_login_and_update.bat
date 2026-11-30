@echo off
cd /d "%~dp0"
chcp 65001 >nul
python login_once.py
if errorlevel 1 goto end
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_weekly.ps1"
:end
pause
