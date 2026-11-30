@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ==== Build BigderKB.exe (1-2 min) ====
python --version >nul 2>&1
if errorlevel 1 (
  echo Python not found. Please install Python first.
  pause
  exit /b
)
echo [1/2] Installing packages (accept the ViGEmBus installer if it pops up)...
python -m pip install --upgrade vgamepad keyboard pyinstaller
echo [2/2] Building...
python -m PyInstaller --noconfirm --onefile --windowed --name BigderKB --collect-all vgamepad bigder_kb.pyw
if exist dist\BigderKB.exe (
  copy /y dist\BigderKB.exe BigderKB.exe >nul
  rmdir /s /q build
  del /q BigderKB.spec
  echo.
  echo Done! BigderKB.exe is in this folder.
) else (
  echo Build failed. Please screenshot the error above.
)
pause
