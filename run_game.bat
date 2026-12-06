@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo          Hamster Go Home - 鼠鼠归村
echo ============================================
echo.

set "PY="
if exist "%~dp0.venv\Scripts\python.exe" set "PY="%~dp0.venv\Scripts\python.exe""

if not defined PY (
  for %%V in (3.13 3.12 3.11 3.10 3.9) do (
    if not defined PY (
      py -%%V -c "import sys" >nul 2>nul
      if not errorlevel 1 set "PY=py -%%V"
    )
  )
)

if not defined PY (
  where python >nul 2>nul
  if not errorlevel 1 set "PY=python"
)

if not defined PY (
  echo [ERROR] Python 3.9-3.13 not found. Please install Python first.
  echo.
  pause
  exit /b 1
)

%PY% -c "import pygame" >nul 2>nul
if errorlevel 1 (
  echo Installing pygame, please wait...
  %PY% -m pip install -r requirements.txt
)

echo Starting game...
echo.
%PY% src/main.py
if errorlevel 1 (
  echo.
  echo [ERROR] Game failed to start. Please check the message above.
)
echo.
pause
