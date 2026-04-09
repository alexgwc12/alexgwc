@echo off
setlocal enabledelayedexpansion

echo.
echo ======================================
echo   Contact Scraper - FAST MODE
echo   (No Translation - Maximum Speed)
echo ======================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if !errorlevel! neq 0 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python from https://www.python.org/
    pause
    exit /b 1
)

REM Check if links.csv exists
if not exist "links.csv" (
    echo [ERROR] links.csv not found!
    echo Please create links.csv with your URLs
    pause
    exit /b 1
)

echo [INFO] Starting Contact Scraper (Fast Mode)...
echo [INFO] Translation disabled for maximum speed
echo.

REM Run the scraper with fast settings
python contact_scraper.py

echo.
echo ======================================
echo [DONE] Check contacts.csv for results
echo ======================================
echo.
pause
