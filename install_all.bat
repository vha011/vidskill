@echo off
chcp 65001 >nul
setlocal

:: Wrapper Windows cho install_all.py (tach rieng voi setup_all.bat cu)
set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"

where python >nul 2>&1
if %ERRORLEVEL% neq 0 (
    where winget >nul 2>&1
    if %ERRORLEVEL% equ 0 (
        echo [INFO] Chua co Python, dang tu cai Python 3.12 bang winget...
        winget install -e --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements
        for /d %%d in ("%LOCALAPPDATA%\Programs\Python\Python312*") do set "PATH=%%d;%%d\Scripts;%PATH%"
    )
)

where python >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [LOI] Khong tim thay Python. Cai Python 3.10-3.12 tai https://python.org ^(tick "Add to PATH"^) roi chay lai.
    pause
    exit /b 1
)

python "%SCRIPT_DIR%\install_all.py" %*
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%
