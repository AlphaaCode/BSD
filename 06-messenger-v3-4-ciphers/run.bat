@echo off
setlocal
cd /d "%~dp0"
title TP06 - Messenger v3 - 4 ciphers
echo === TP06 - Messenger v3 - 4 ciphers ===
call "%~dp0..\..\scripts\start_server.bat" 8763 server_4ciphers.py "TP06 server - ws://localhost:8763" || goto :fail
echo [run] Opening the sender and the receiver...
start "" "%~dp0sender_4ciphers.html"
start "" "%~dp0receiver_4ciphers.html"
echo.
echo Done. To stop, close the "TP06 server" window.
exit /b 0

:fail
echo.
echo Something went wrong - read the messages above.
pause
exit /b 1
