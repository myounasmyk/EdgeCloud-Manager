@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title EdgeCloud Manager
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

echo.
echo EdgeCloud Manager
echo Starting the farm dashboard. Please wait...
echo.

set "PYEXE="
where py >nul 2>&1
if %ERRORLEVEL%==0 (
  py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
  if %ERRORLEVEL%==0 set "PYEXE=py -3"
)
if not defined PYEXE (
  where python >nul 2>&1
  if %ERRORLEVEL%==0 (
    python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
    if %ERRORLEVEL%==0 set "PYEXE=python"
  )
)
if not defined PYEXE (
  where python3 >nul 2>&1
  if %ERRORLEVEL%==0 (
    python3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
    if %ERRORLEVEL%==0 set "PYEXE=python3"
  )
)

if not defined PYEXE (
  echo Python 3.11 or newer was not found.
  echo.
  echo Install Python from https://www.python.org/downloads/
  echo During setup, tick "Add python.exe to PATH".
  echo Then double-click start.bat again.
  echo.
  pause
  exit /b 1
)

%PYEXE% "%~dp0scripts\start.py" %*
set "CODE=%ERRORLEVEL%"
if not "%CODE%"=="0" (
  echo.
  echo EdgeCloud Manager did not start. Read the message above.
  echo.
  pause
)
exit /b %CODE%
