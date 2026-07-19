@echo off
echo Starting Ecommerce Application...

:: Set working directory
cd /d %~dp0

:: Activate virtual environment
if exist venv\Scripts\activate (
    call venv\Scripts\activate
) else (
    echo Virtual environment not found! Please run run_app.bat first to set up the environment.
    pause
    exit /b
)

:: Re-seed database to ensure latest videos and prices
echo Updating database content...
flask --app app seed-db

:: Open browser
echo Opening browser...
start http://127.0.0.1:5000

:: Start the app
echo Server is starting...
python app.py

pause
