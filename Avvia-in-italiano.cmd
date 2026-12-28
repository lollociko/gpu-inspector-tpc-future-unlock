@echo off
cd /d "%~dp0"
if exist "GPU-Inspector-Desktop.exe" (
  start "" "%~dp0GPU-Inspector-Desktop.exe" --lang it
) else (
  py -3 "%~dp0gpu_desktop.py" --lang it
  if errorlevel 1 pause
)
