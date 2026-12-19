@echo off
setlocal EnableExtensions DisableDelayedExpansion
where.exe codex >nul 2>&1
if errorlevel 1 (
  echo Codex CLI was not found. Install Codex CLI or run Install.cmd for the standalone skill.
  goto failed
)
call codex plugin marketplace add "%~dp0."
if errorlevel 1 goto failed
call codex plugin add real-world-map-builder@billiz-maps
if errorlevel 1 goto failed
call "%~dp0plugins\real-world-map-builder\skills\real-world-map-builder\Install.cmd" --runtime-only
if errorlevel 1 goto failed
echo Real World Map Builder is ready. Start a new Codex chat.
if "%~1"=="" pause
exit /b 0
:failed
echo Setup did not finish. See the message above.
if "%~1"=="" pause
exit /b 1
