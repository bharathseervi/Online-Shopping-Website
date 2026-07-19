@echo off
echo Starting Ecommerce App...

if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
    call venv\Scripts\activate
    pip install -r requirements.txt
) else (
    call venv\Scripts\activate
)

if not exist instance\ecommerce.db (
    echo Initializing database...
    if not exist instance mkdir instance
    flask --app app init-db
    echo Seeding database...
    flask --app app seed-db
)

echo Opening browser...
start http://127.0.0.1:5000

echo Running Application...
python app.py
pause
