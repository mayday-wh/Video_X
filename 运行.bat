@echo off
setlocal

chcp 65001 >nul

cd /d "%~dp0"

set "ENTRY=main.py"
set "UV_LINK_MODE=copy"

if not exist "%ENTRY%" (
    echo [ERROR] Entry file not found: %ENTRY%
    echo.
    pause
    exit /b 1
)

where uv >nul 2>nul
if errorlevel 1 (
    echo [ERROR] uv was not found. Install uv first, then run this script again.
    echo.
    pause
    exit /b 1
)

echo [INFO] Starting Video_X...
echo [INFO] Command: uv run python %ENTRY%
echo.

uv run python "%ENTRY%"

echo.
if %errorlevel% neq 0 (
    echo [ERROR] Video_X exited with an error. Check the output above.
) else (
    echo [DONE] Video_X closed normally.
)

echo.
pause
