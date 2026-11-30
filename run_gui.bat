@echo off
cd /d "%~dp0"
python -c "import vgamepad, keyboard" >nul 2>&1
if errorlevel 1 python -m pip install vgamepad keyboard
start "" pythonw bigder_kb.pyw
