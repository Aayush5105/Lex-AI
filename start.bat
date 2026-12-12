@echo off
title Lex AI
cd /d "%~dp0"
echo Starting Lex AI...
echo Your browser will open https://127.0.0.1:5001 in a few seconds.
echo Keep this window open. Close it (or press Ctrl+C) to stop Lex AI.
echo.
start "" /min cmd /c "timeout /t 6 /nobreak >nul & start https://127.0.0.1:5001"
".venv\Scripts\python.exe" -m flask --app app run --host 127.0.0.1 --port 5001 --cert cert.pem --key key.pem
pause
