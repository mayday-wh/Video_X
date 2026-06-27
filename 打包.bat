@echo off
setlocal

chcp 65001 >nul
cd /d "%~dp0"

set "APP_NAME=Video_X"
set "APP_VERSION=3.0"
set "RELEASE_DIR=v%APP_VERSION%"
set "ENTRY=main.py"
set "ICON_DIR=logo"
set "ICON="
set "DATA_FILE="
set "UV_LINK_MODE=copy"

title Build Video_X

echo ======================================================
echo              Video_X PyInstaller Build
echo ======================================================
echo.

where uv >nul 2>nul
if errorlevel 1 (
    echo [ERROR] uv was not found. Install uv first, then run this script again.
    echo.
    pause
    exit /b 1
)

if not exist "%ENTRY%" (
    echo [ERROR] Entry file not found: %ENTRY%
    echo.
    pause
    exit /b 1
)

if not exist "%ICON_DIR%\" (
    echo [ERROR] Icon folder not found: %ICON_DIR%
    echo Put any .ico file into the logo folder and run this script again.
    echo.
    pause
    exit /b 1
)

for %%I in (%ICON_DIR%\*.ico) do (
    set "ICON=%%~fI"
    goto :ICON_FOUND
)

echo [ERROR] No .ico file found in the %ICON_DIR% folder.
echo Put any .ico file into the logo folder and run this script again.
echo.
pause
exit /b 1

:ICON_FOUND
echo [INFO] App name: %APP_NAME%
echo [INFO] Version: v%APP_VERSION%
echo [INFO] Entry: %ENTRY%
echo [INFO] Icon: %ICON%

echo [INFO] Cleaning old build files...
if exist build rd /s /q build
if exist "%APP_NAME%.spec" del /q "%APP_NAME%.spec"

echo [INFO] Starting PyInstaller via uv...
echo.

uv run --extra build python -m PyInstaller --clean --noconsole --onefile --icon="%ICON%" --name "%APP_NAME%" "%ENTRY%"

echo.
if %errorlevel% neq 0 (
    echo [ERROR] Build failed. Check the output above.
    echo.
    pause
    exit /b 1
)

if "%DATA_FILE%"=="" goto BUILD_DONE
if not exist "%DATA_FILE%" (
    echo [WARN] %DATA_FILE% not found. Skip copying data file.
    goto BUILD_DONE
)

copy /Y "%DATA_FILE%" "dist\%DATA_FILE%" >nul
echo [INFO] Copied %DATA_FILE% to dist.

:BUILD_DONE
if not exist "%RELEASE_DIR%" mkdir "%RELEASE_DIR%"
copy /Y "dist\%APP_NAME%.exe" "%RELEASE_DIR%\%APP_NAME%.exe" >nul
echo [DONE] Build succeeded: dist\%APP_NAME%.exe
echo [DONE] Release copy: %RELEASE_DIR%\%APP_NAME%.exe
echo.
pause
