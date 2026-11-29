@echo off
:: ampCAP launcher
:: Double-click to start the app, then open http://127.0.0.1:8000

setlocal

set APP_DB_PATH=%CD%\data\app.db

echo Starting ampCAP...
echo Database: %APP_DB_PATH%
echo.

python -m uvicorn app:app --app-dir delivery-boundary --host 127.0.0.1 --port 8000

pause
