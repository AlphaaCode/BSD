@echo off
setlocal
cd /d "%~dp0"
title TP08 - Messenger v5 - accounts with salted password hashes
echo === TP08 - Messenger v5 - accounts with salted password hashes ===
call "%~dp0..\..\scripts\start_server.bat" 8766 server_v5.py "TP08 server - ws://localhost:8766" || goto :fail
echo [run] Opening two clients (register two users)...
start "" "%~dp0client_v5.html"
start "" "%~dp0client_v5.html"
echo.
echo Done. To stop, close the "TP08 server" window.
exit /b 0

:fail
echo.
echo Something went wrong - read the messages above.
pause
exit /b 1
