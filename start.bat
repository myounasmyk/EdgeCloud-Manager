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
  for %%V in (3.12 3.14 3.13 3.11) do (
    if not defined PYEXE (
      py -%%V -c "import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] <= (3, 14) else 1)" >nul 2>&1
      if not errorlevel 1 set "PYEXE=py -%%V"
    )
  )
)
if not defined PYEXE (
  where python >nul 2>&1
  if %ERRORLEVEL%==0 (
    python -c "import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] <= (3, 14) else 1)" >nul 2>&1
    if not errorlevel 1 set "PYEXE=python"
  )
)
if not defined PYEXE (
  where python3 >nul 2>&1
  if %ERRORLEVEL%==0 (
    python3 -c "import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] <= (3, 14) else 1)" >nul 2>&1
    if not errorlevel 1 set "PYEXE=python3"
  )
)

if not defined PYEXE (
  echo Python 3.11, 3.12, 3.13 or 3.14 was not found.
  echo.
  echo Install Python 3.12 or 3.14 from https://www.python.org/downloads/
  echo Python 3.15 is too new for one required package.
  echo During setup, tick "Add python.exe to PATH".
  echo Then double-click start.bat again.
  echo.
  if not defined CI pause
  exit /b 1
)

%PYEXE% "%~dp0scripts\start.py" %*
set "CODE=%ERRORLEVEL%"
if not "%CODE%"=="0" (
  echo.
  echo EdgeCloud Manager did not start. Read the message above.
  echo.
  if not defined CI pause
)
exit /b %CODE%
