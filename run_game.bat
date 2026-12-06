@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo          Hamster Go Home - 鼠鼠归村
echo ============================================
echo Starting game...
echo.
"%~dp0.venv\Scripts\python.exe" src/main.py
if errorlevel 1 (
  echo.
  echo [ERROR] Game failed to start.
  echo Please check the error message above.
)
echo.
pause
