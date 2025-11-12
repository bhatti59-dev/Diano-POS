@echo off
cd /d C:\Users\HZ\diano_pos
call venv\Scripts\activate
start "" python manage.py runserver 0.0.0.0:8000
timeout /t 3 >nul
start http://127.0.0.1:8000

