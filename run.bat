@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src;%PYTHONPATH%"
if defined PYTHON_EXE (
  "%PYTHON_EXE%" -m configlang %*
) else (
  py -3 -m configlang %*
)
exit /b %errorlevel%
