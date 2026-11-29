#!/usr/bin/env bash
# ampCAP launcher
# Run: ./start.sh   then open http://127.0.0.1:8000

set -euo pipefail

export APP_DB_PATH="$(pwd)/data/app.db"

echo "Starting ampCAP..."
echo "Database: $APP_DB_PATH"
echo ""

python -m uvicorn app:app --app-dir delivery-boundary --host 127.0.0.1 --port 8000
