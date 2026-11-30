@echo off
chcp 65001 >nul
setlocal

:: Bat muse2api + mo Dashboard de add tai khoan Muse bang Chrome Extension
set "REPO_DIR=%~dp0"
if "%REPO_DIR:~-1%"=="\" set "REPO_DIR=%REPO_DIR:~0,-1%"
set "MUSE_DIR=%REPO_DIR%\..\muse2api"
set "PY=%MUSE_DIR%\.venv\Scripts\python.exe"

if not exist "%PY%" (
    echo [LOI] Chua cai muse2api tai %MUSE_DIR%. Chay install_all.bat truoc!
    pause
    exit /b 1
)

echo Dang khoi dong muse2api tai http://127.0.0.1:18610/dashboard ...
start "" "http://127.0.0.1:18610/dashboard"
cd /d "%MUSE_DIR%"
"%PY%" -m muse2api
pause
