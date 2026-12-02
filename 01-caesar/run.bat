@echo off
rem TP01 launcher (Windows). Self-contained: creates .venv, installs the packages, runs what you pick.
setlocal
cd /d "%~dp0"
title TP01 - Caesar cipher
rem Python then never fails on accents or arrows in a non-UTF-8 console.
set "PYTHONUTF8=1"
echo === TP01 - Caesar cipher ===
echo   1  Caesar GUI (desktop app)
echo   2  Caesar web tool (browser)
echo   3  Caesar cipher in the terminal
echo   4  Alphabet -^> number matrix (A=0 ... Z=25)
echo   5  Run the tests
set "opt=%~1"
if not defined opt set /p "opt=Choose 1-5 [1]: "
if not defined opt set "opt=1"

if "%opt%"=="2" (
  echo [run] Opening caesar_web.html in your browser...
  start "" "%~dp0caesar_web.html"
  exit /b 0
)
if "%opt%"=="5" goto :tests
set "script="
if "%opt%"=="1" set "script=caesar_gui.py"
if "%opt%"=="3" set "script=caesar_cli.py"
if "%opt%"=="4" set "script=alphabet_matrix.py"
if not defined script (echo [error] Unknown choice "%opt%". & goto :fail)

call :venv requirements.txt || goto :fail
echo [run] python %script%
"%PY%" "%script%" || goto :fail
if "%opt%"=="4" pause
exit /b 0

:tests
call :venv requirements.txt || goto :fail
call :venv requirements-dev.txt || goto :fail
echo [test] pytest (Python)
"%PY%" -m pytest -q || goto :fail
where node >nul 2>nul
if errorlevel 1 (
  echo [skip] Node.js not found - the JavaScript tests were NOT run. Install Node 18+ from https://nodejs.org
) else (
  echo [test] node --test (JavaScript)
  node --test tests/caesar.test.js || goto :fail
)
echo.
echo [ok] Tests finished.
pause
exit /b 0

rem :venv REQUIREMENTS_FILE - create .venv on the first run, install the file whenever it changes, set PY.
:venv
set "PY=%CD%\.venv\Scripts\python.exe"
if exist "%PY%" goto :deps
echo [setup] Creating a Python virtual environment in ".venv" (first run only)...
where py >nul 2>nul
if %errorlevel%==0 (py -3 -m venv .venv) else (python -m venv .venv)
if not exist "%PY%" (
  echo [error] Could not create a virtual environment.
  echo         Install Python 3.9+ from https://www.python.org/downloads/
  echo         and tick "Add python.exe to PATH" during setup.
  exit /b 1
)
:deps
fc /b %1 ".venv\%1.installed" >nul 2>nul && exit /b 0
echo [setup] Installing Python packages from %1...
"%PY%" -m pip install --disable-pip-version-check -q -r %1
if errorlevel 1 (
  echo [error] pip install failed - check your internet connection and the messages above.
  exit /b 1
)
copy /y %1 ".venv\%1.installed" >nul
exit /b 0

:fail
echo.
echo Something went wrong - read the messages above.
pause
exit /b 1
