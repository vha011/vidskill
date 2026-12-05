@echo off
chcp 65001 >nul
rem Dung: new-project.bat <skill> <slug> [--theme=<ten>] [--dest=<thu-muc>]   |   new-project.bat <skill> --theme=list
rem Boc cho new-project.ps1, khong can Git Bash.
setlocal
rem Chot duong dan ps1 TRUOC khi shift: sau shift, %0 la tham so da dich nen %~dp0 khong con la thu muc cua file .bat nay.
set "PS1=%~dp0new-project.ps1"
set "SKILL=%~1"
set "SLUG="
set "THEME="
set "DEST="
shift
:parse
if "%~1"=="" goto run
set "A=%~1"
if /i "%A:~0,8%"=="--theme=" (
    set "THEME=%A:~8%"
) else if /i "%A%"=="--theme" (
    set "THEME=%~2"
    shift
) else if /i "%A:~0,7%"=="--dest=" (
    set "DEST=%A:~7%"
) else if /i "%A%"=="--dest" (
    set "DEST=%~2"
    shift
) else if not defined SLUG (
    set "SLUG=%~1"
)
shift
goto parse
:run
if "%SKILL%"=="" (
    echo Dung: new-project.bat ^<skill^> ^<slug^> [--theme=^<ten^>]
    exit /b 1
)
if defined DEST (set DESTARG=-Dest "%DEST%") else (set "DESTARG=")
if defined THEME (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" "%SKILL%" "%SLUG%" -Theme "%THEME%" %DESTARG%
) else (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" "%SKILL%" "%SLUG%" %DESTARG%
)
exit /b %ERRORLEVEL%
