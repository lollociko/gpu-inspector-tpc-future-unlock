@echo off
cd /d "%~dp0"
if exist "gpu-inspector.exe" (
  "%~dp0gpu-inspector.exe" --summary --lang it
) else (
  py -3 "%~dp0gpu_cli.py" --summary --lang it
)
pause
