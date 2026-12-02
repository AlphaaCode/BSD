@echo off
setlocal
cd /d "%~dp0"
title TP01 - Caesar cipher
echo === TP01 - Caesar cipher ===
echo   1  Caesar GUI (desktop app)
echo   2  Caesar web tool (browser)
echo   3  Caesar encryption in the terminal
echo   4  Alphabet -^> number matrix (A=0 ... Z=25)
set "opt=%~1"
if not defined opt set /p "opt=Choose 1-4 [1]: "
if not defined opt set "opt=1"

if "%opt%"=="2" (
  echo [run] Opening caesar_web.html in your browser...
  start "" "%~dp0caesar_web.html"
  exit /b 0
)
set "script="
if "%opt%"=="1" set "script=caesar_gui.py"
if "%opt%"=="3" set "script=caesar_cli.py"
if "%opt%"=="4" set "script=alphabet_matrix.py"
if not defined script (echo [error] Unknown choice "%opt%". & goto :fail)

call "%~dp0..\..\scripts\venv.bat" || goto :fail
echo [run] python %script%
"%PY%" "%script%" || goto :fail
if "%opt%"=="4" pause
exit /b 0

:fail
echo.
echo Something went wrong - read the messages above.
pause
exit /b 1
