@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================
echo  Building CDNNodePicker.exe (onefile, no console)
echo ============================================

py -m PyInstaller --clean --noconfirm -F -w --name CDNNodePicker --hidden-import PIL.ImageTk cdn_picker.py
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed.
    pause
    exit /b 1
)

echo.
echo [OK] exe: %cd%\dist\CDNNodePicker.exe
pause
