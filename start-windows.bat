@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt
if errorlevel 1 pause & exit /b 1
start "Studio" python app.py
timeout /t 3 /nobreak >nul
start http://127.0.0.1:8000
