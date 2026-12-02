@echo off
rem Runs the Python (pytest) and JavaScript (node --test) tests: same as choice 5 of run.bat.
call "%~dp0run.bat" 5
exit /b %errorlevel%
