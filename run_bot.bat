@echo off
title Telegram GPT Bot 24/7 Auto-Restart Loop
cd /d "%~dp0"

:loop
echo [%date% %time%] Starting Telegram GPT Bot... >> bot_runner.log
py -3 main.py >> bot_runner.log 2>&1
echo [%date% %time%] Bot exited or crashed. Restarting in 5 seconds... >> bot_runner.log
timeout /t 5 /nobreak >nul
goto loop
