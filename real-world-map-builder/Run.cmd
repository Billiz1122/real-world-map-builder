@echo off
setlocal
call "%~dp0Install.cmd" --run %*
exit /b %errorlevel%
