@echo off
setlocal EnableExtensions DisableDelayedExpansion
if not defined LOCALAPPDATA exit /b 1
set "BIN=%LOCALAPPDATA%\RealWorldMapBuilder\installer\uv-0.12.19"
set "UV=%BIN%\uv.exe"
if exist "%UV%" goto run
echo Preparing the private Python installer... 1>&2
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $dir=New-Item -Force -ItemType Directory -Path $env:BIN; $zip=Join-Path $dir.FullName 'uv.zip'; curl.exe --fail --location --silent --show-error --retry 2 --max-time 180 --proto '=https' -o $zip 'https://github.com/astral-sh/uv/releases/download/0.12.19/uv-x86_64-pc-windows-msvc.zip'; if($LASTEXITCODE -ne 0 -or [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($zip))).Replace('-','') -ne '6dbb02d79e419522f1c500f0adb1cddcff0cda7d59b0d66ea7f5e3b4a1b2f5f0'){throw 'uv download or checksum failed'}; [void][Reflection.Assembly]::LoadWithPartialName('System.IO.Compression.FileSystem'); $z=[IO.Compression.ZipFile]::OpenRead($zip); try{[IO.Compression.ZipFileExtensions]::ExtractToFile($z.GetEntry('uv.exe'), $env:UV, $true)}finally{$z.Dispose()}; if(!(Test-Path -LiteralPath $env:UV)){throw 'uv.exe missing'}"
if errorlevel 1 goto failed
:run
set "PATH=%BIN%;%PATH%"
set "UV_PYTHON_INSTALL_DIR=%LOCALAPPDATA%\RealWorldMapBuilder\installer\python"
"%UV%" run --no-project --no-config --python 3.11 "%~dp0scripts\bootstrap.py" %*
if /i "%~1"=="--run" exit /b %errorlevel%
if errorlevel 1 goto failed
if "%~1"=="" pause
exit /b 0
:failed
echo Command failed. Check the message above and retry. 1>&2
if "%~1"=="" pause
exit /b 1
