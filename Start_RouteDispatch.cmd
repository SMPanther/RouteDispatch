@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Preparing the Python 3.11 environment...
    py -3.11 -m venv .venv
    if errorlevel 1 goto failed
)
set "RD_PY=.venv\Scripts\python.exe"
if not exist ".venv\routedispatch-requirements.txt" goto install
fc /b requirements.txt ".venv\routedispatch-requirements.txt" >nul
if errorlevel 1 goto install
goto launch

:install
echo Installing RouteDispatch packages...
"%RD_PY%" -m pip install -r requirements.txt
if errorlevel 1 goto failed
copy /y requirements.txt ".venv\routedispatch-requirements.txt" >nul

:launch
if not exist ".env" copy ".env.example" ".env" >nul
"%RD_PY%" main.py
if errorlevel 1 goto failed
exit /b 0

:failed
echo RouteDispatch could not start. Check the message above.
pause
exit /b 1
