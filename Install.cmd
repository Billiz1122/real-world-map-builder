@echo off
setlocal
call "%~dp0real-world-map-builder\Install.cmd" %*
exit /b %errorlevel%
