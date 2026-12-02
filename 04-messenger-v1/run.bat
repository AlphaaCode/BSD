@echo off
rem TP04 launcher (Windows). Self-contained: nothing to install to use the pages.
setlocal
cd /d "%~dp0"
title TP04 - Messenger v1
echo === TP04 - Messenger v1 (browser only, no server) ===
echo   1  Open the sender and the receiver (two tabs)
echo   2  Run the tests
set "opt=%~1"
if not defined opt set /p "opt=Choose 1-2 [1]: "
if not defined opt set "opt=1"
if "%opt%"=="1" (
  rem Both tabs must be in the SAME browser: they share its localStorage (Chrome or Edge, see README).
  echo [run] Opening sender.html and receiver.html in your browser...
  start "" "%~dp0sender.html"
  start "" "%~dp0receiver.html"
  exit /b 0
)
if not "%opt%"=="2" (echo [error] Unknown choice "%opt%". & goto :fail)

rem The ciphers are JavaScript (they run in the browser), so the tests need Node.js only.
where node >nul 2>nul
if errorlevel 1 (
  echo [error] Node.js not found: install Node 18+ from https://nodejs.org to run the tests.
  goto :fail
)
echo [test] node --test (JavaScript)
node --test tests/suite.test.js tests/channel.test.js || goto :fail
echo.
echo [ok] Tests finished.
pause
exit /b 0

:fail
echo.
echo Something went wrong - read the messages above.
pause
exit /b 1
