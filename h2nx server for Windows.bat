@echo off
rem h2nx's multiplayer server on a Windows PC: double-click this file, or drop your Halo 2 .iso on it for the always
rem open server. --help lists the options.
setlocal
chcp 65001 >nul
title h2nx server
set "HERE=%~dp0"
if not exist "%HERE%server\h2nx_server.py" (
  echo Extract the whole archive first: right-click, Extract All. Then start this file from the extracted folder.
  pause
  exit /b 1
)
set "PY="
call :try py -3
if not defined PY call :try python
if not defined PY for /d %%D in ("%LocalAppData%\Programs\Python\Python3*") do call :try "%%~D\python.exe"
if defined PY goto ready
echo Python is missing. Windows is about to install it, from python.org, with its own winget.
winget install --id Python.Python.3.12 --exact --source winget --scope user
call :try "%LocalAppData%\Programs\Python\Python312\python.exe"
if defined PY goto ready
echo.
echo Python could not be installed. Install it from https://www.python.org/downloads/ then start again.
pause
exit /b 1

:ready
%PY% -I -X utf8 "%HERE%server\h2nx_server.py" %*
if errorlevel 1 pause
exit /b

:try
%* -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if not errorlevel 1 set PY=%*
exit /b
