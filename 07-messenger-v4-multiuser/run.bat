@echo off
setlocal
cd /d "%~dp0"
title TP07 - Messenger v4 - multi-user chat + eavesdropper
echo === TP07 - Messenger v4 - multi-user chat + eavesdropper ===
call "%~dp0..\..\scripts\start_server.bat" 8764 ultimate_server.py "TP07 server - ws://localhost:8764" || goto :fail
echo [run] Opening two chat users and the hacker bot...
start "" "%~dp0ultimate_messenger.html"
start "" "%~dp0ultimate_messenger.html"
start "" "%~dp0hacker_bot.html"
echo.
echo Done. To stop, close the "TP07 server" window.
exit /b 0

:fail
echo.
echo Something went wrong - read the messages above.
pause
exit /b 1
