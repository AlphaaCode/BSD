@echo off
rem TP07 launcher (Windows). Self-contained: creates .venv, installs websockets, starts the relay and opens
rem two chat windows + the spy page as soon as the server listens. Choice 2 runs the tests.
setlocal
cd /d "%~dp0"
title TP07 - Messenger v4 (group chat + spy, port 8764)
rem Python then never fails on accents or Arabic in a non-UTF-8 console.
set "PYTHONUTF8=1"
echo === TP07 - Messenger v4 (group chat + spy, relay on port 8764) ===
echo   1  Start the server and open two chat windows + the spy page
echo   2  Run the tests
set "opt=%~1"
if not defined opt set /p "opt=Choose 1-2 [1]: "
if not defined opt set "opt=1"
if "%opt%"=="2" goto :tests
if not "%opt%"=="1" (echo [error] Unknown choice "%opt%". & goto :fail)

call :venv requirements.txt || goto :fail
echo [run] Starting the relay on ws://localhost:8764.
echo       ultimate_server.py opens the three pages itself once the port answers (--open).
echo       Keep this window open: it shows everything the server receives. Ctrl+C stops it.
"%PY%" ultimate_server.py --open || goto :fail
exit /b 0

:tests
call :venv requirements.txt || goto :fail
call :venv requirements-dev.txt || goto :fail
echo [test] pytest (server: real relay on a free port)
"%PY%" -m pytest -q || goto :fail
where node >nul 2>nul
if errorlevel 1 (
  echo [skip] Node.js not found - the JavaScript tests were NOT run. Install Node 18+ from https://nodejs.org
) else (
  echo [test] node --test (pages: ciphers, relay client and spy)
  node --test tests/suite.test.js tests/ciphers.test.js tests/relay.test.js tests/attack.test.js || goto :fail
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
