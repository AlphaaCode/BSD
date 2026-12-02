@echo off
rem TP03 launcher (Windows). Self-contained: nothing to install to use the page.
setlocal
cd /d "%~dp0"
title TP03 - Cipher suite
echo === TP03 - Cipher suite (Caesar + Vigenere) ===
echo   1  Open the cipher suite in your browser
echo   2  Run the tests
set "opt=%~1"
if not defined opt set /p "opt=Choose 1-2 [1]: "
if not defined opt set "opt=1"
if "%opt%"=="1" (
  echo [run] Opening cipher_suite.html in your browser...
  start "" "%~dp0cipher_suite.html"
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
node --test tests/suite.test.js || goto :fail
echo.
echo [ok] Tests finished.
pause
exit /b 0

:fail
echo.
echo Something went wrong - read the messages above.
pause
exit /b 1
