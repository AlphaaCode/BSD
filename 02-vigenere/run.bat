@echo off
setlocal
cd /d "%~dp0"
title TP02 - Vigenere cipher
echo === TP02 - Vigenere cipher ===
echo   1  Vigenere web tool (browser)
echo   2  Vigenere encrypt/decrypt in the terminal
set "opt=%~1"
if not defined opt set /p "opt=Choose 1-2 [1]: "
if not defined opt set "opt=1"

if "%opt%"=="1" (
  echo [run] Opening vigenere_web.html in your browser...
  start "" "%~dp0vigenere_web.html"
  exit /b 0
)
if not "%opt%"=="2" (echo [error] Unknown choice "%opt%". & goto :fail)
call "%~dp0..\..\scripts\venv.bat" || goto :fail
echo [run] python vigenere_cli.py
"%PY%" vigenere_cli.py || goto :fail
exit /b 0

:fail
echo.
echo Something went wrong - read the messages above.
pause
exit /b 1
