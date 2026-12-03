@echo off
chcp 65001 >nul
cd /d "%~dp0"

rem Prefer the packaged single-file exe (no Python required)
if exist "dist\CDNNodePicker.exe" (
    start "" "dist\CDNNodePicker.exe"
    exit /b 0
)

if not exist "cdn_picker.py" (
    echo [ERROR] cdn_picker.py not found in %cd%
    pause
    exit /b 1
)

rem Fall back to source: prefer pythonw (no console window)
where pythonw >nul 2>&1
if not errorlevel 1 (
    start "" pythonw "cdn_picker.py"
    exit /b 0
)

rem Then the official Python launcher
where py >nul 2>&1
if not errorlevel 1 (
    start "" py "cdn_picker.py"
    exit /b 0
)

where python >nul 2>&1
if not errorlevel 1 (
    python "cdn_picker.py"
    exit /b 0
)

echo [ERROR] Python 3 not found and no packaged exe available.
echo Install Python 3.10+ from https://www.python.org/downloads/ and enable "Add python.exe to PATH".
pause
exit /b 1
