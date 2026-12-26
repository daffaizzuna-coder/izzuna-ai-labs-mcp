@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python Launcher tidak ditemukan. Install Python 3.11 atau 3.12 dan centang Add Python to PATH.
  pause
  exit /b 1
)
if not exist ".venv" py -3.11 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m izzuna_mcp.server
pause
