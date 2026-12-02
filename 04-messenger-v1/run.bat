@echo off
setlocal
cd /d "%~dp0"
echo === TP04 - Messenger v1 (browser only, no server) ===
echo   1  Sender + receiver in two tabs (talk through localStorage)
echo   2  Single-page secure messenger
set "opt=%~1"
if not defined opt set /p "opt=Choose 1-2 [1]: "
if not defined opt set "opt=1"
if "%opt%"=="1" (
  echo [run] Opening sender.html and receiver.html - use Chrome or Edge, see README.
  start "" "%~dp0sender.html"
  start "" "%~dp0receiver.html"
  exit /b 0
)
if "%opt%"=="2" (
  echo [run] Opening messenger_single_page.html...
  start "" "%~dp0messenger_single_page.html"
  exit /b 0
)
echo [error] Unknown choice "%opt%".
pause
exit /b 1
