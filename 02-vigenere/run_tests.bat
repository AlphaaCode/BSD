@echo off
setlocal
cd /d "%~dp0"
title TP02 - tests
if not exist .venv\Scripts\python.exe (
  echo [setup] Creation de .venv ^(premiere fois^)...
  where py >nul 2>nul && (py -3 -m venv .venv) || (python -m venv .venv)
)
set "PY=%CD%\.venv\Scripts\python.exe"
if not exist "%PY%" (echo [erreur] Python 3.9+ requis. & goto :end)
"%PY%" -m pip install -q --disable-pip-version-check pytest
echo === Tests Python ===
"%PY%" -m pytest -q tests
echo === Tests JavaScript ===
where node >nul 2>nul && (node --test tests/vigenere.test.js) || echo Node.js absent : tests JavaScript ignores.
:end
pause
