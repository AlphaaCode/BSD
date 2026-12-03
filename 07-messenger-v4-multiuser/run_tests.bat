@echo off
rem Runs the Python (pytest) and JavaScript (node --test) tests: same as choice 2 of run.bat.
call "%~dp0run.bat" 2
exit /b %errorlevel%
