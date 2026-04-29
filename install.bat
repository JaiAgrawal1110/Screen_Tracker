@echo off
setlocal EnableDelayedExpansion

echo ============================================================
echo   Smart Screen Time ^& Chrome Tab Usage Tracker
echo   Windows Installer
echo ============================================================
echo.

:: Check Python
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found in PATH.
    echo         Download from https://python.org and add to PATH.
    pause
    exit /b 1
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo [OK] Python %PYVER% found

:: Check pip
where pip >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] pip not found. Try: python -m ensurepip --upgrade
    pause
    exit /b 1
)
echo [OK] pip found

echo.
echo [1/4] Creating virtual environment...
if exist venv (
    echo       (venv already exists, skipping)
) else (
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created
)

echo.
echo [2/4] Activating virtual environment...
call venv\Scripts\activate.bat
echo [OK] Virtual environment active

echo.
echo [3/4] Installing dependencies...
pip install --upgrade pip -q
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Some packages failed to install.
    echo         Check requirements.txt and try again.
    pause
    exit /b 1
)
echo [OK] All dependencies installed

echo.
echo [4/4] Running pywin32 post-install...
python -m pywin32_postinstall -install >nul 2>&1
echo [OK] pywin32 configured

echo.
echo ============================================================
echo   Installation complete!
echo.
echo   To start the tracker:
echo     python main.py
echo.
echo   To run in background (no GUI):
echo     python main.py --no-gui
echo.
echo   To run tests:
echo     python tests\test_suite.py
echo ============================================================
echo.

set /p LAUNCH="Launch now? (y/n): "
if /i "%LAUNCH%"=="y" (
    start pythonw main.py
    echo Tracker launched in background.
)

pause
