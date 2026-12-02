@echo off
rem Runs the JavaScript tests (node --test): same as choice 2 of run.bat.
call "%~dp0run.bat" 2
exit /b %errorlevel%
