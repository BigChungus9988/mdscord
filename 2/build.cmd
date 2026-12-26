@echo off
cd /d "%~dp0"
echo Building MusicBot.exe...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0launcher\build.ps1"
if errorlevel 1 (
  echo.
  echo Build failed. See the message above.
  pause
  exit /b 1
)
start "" "%~dp0MusicBot.exe"
