@echo off
setlocal
cd /d "%~dp0"
title TP02 - CryptoBox Vigenere
echo === TP02 - CryptoBox Vigenere ===
echo   1  Interface web (navigateur)
echo   2  Version terminal
set "opt=%~1"
if not defined opt set /p "opt=Choix 1-2 [1]: "
if not defined opt set "opt=1"
if "%opt%"=="1" (
  echo [run] Ouverture de vigenere_web.html...
  start "" "%~dp0vigenere_web.html"
  exit /b 0
)
if not "%opt%"=="2" (echo [erreur] Choix inconnu "%opt%". & goto :fail)
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% vigenere_cli.py || goto :fail
exit /b 0
:fail
echo.
echo Erreur - lisez les messages ci-dessus. Python 3.9+ requis : https://www.python.org/downloads/
pause
exit /b 1
