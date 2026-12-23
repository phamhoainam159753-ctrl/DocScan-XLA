@echo off
chcp 65001 >nul
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\launch.ps1"
if errorlevel 1 (
    echo.
    echo [LOI] Khong the khoi chay DocScan XLA. Xem thong bao phia tren.
    pause
    exit /b 1
)
