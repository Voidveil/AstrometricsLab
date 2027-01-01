@echo off
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
    start "" "AstrometricsLab.html"
    exit /b
)
python launch.py
if errorlevel 1 (
    echo Opening the portable catalog instead.
    start "" "AstrometricsLab.html"
    pause
)
