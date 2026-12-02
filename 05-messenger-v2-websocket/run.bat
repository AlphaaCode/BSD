@echo off
setlocal
cd /d "%~dp0"
title TP05 - Messenger v2 - WebSocket relay + Caesar/Vigenere
echo === TP05 - Messenger v2 - WebSocket relay + Caesar/Vigenere ===
call "%~dp0..\..\scripts\start_server.bat" 8762 server.py "TP05 server - ws://localhost:8762" || goto :fail
echo [run] Opening the sender and the receiver...
start "" "%~dp0sender_websocket.html"
start "" "%~dp0receiver_websocket.html"
echo.
echo Done. To stop, close the "TP05 server" window.
exit /b 0

:fail
echo.
echo Something went wrong - read the messages above.
pause
exit /b 1
