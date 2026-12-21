@echo off
setlocal
cd /d "%~dp0"
where uv >nul 2>nul
if errorlevel 1 (
  echo Install uv from PowerShell with: winget install --id astral-sh.uv -e
  echo Then reopen this launcher.
  if "%~1"=="" pause
  exit /b 1
)
uv run --locked camera.py %*
if errorlevel 1 (
  if "%~1"=="" pause
  exit /b 1
)
