#!/usr/bin/env bash
set -euo pipefail

echo "Waiting for MySQL at ${DB_HOST:-db}:${DB_PORT:-3306}..."
python - <<'PY'
import os, socket, time
host = os.environ.get("DB_HOST", "db")
port = int(os.environ.get("DB_PORT", "3306"))
for _ in range(60):
    try:
        with socket.create_connection((host, port), timeout=2):
            print("MySQL is reachable.")
            break
    except OSError:
        time.sleep(1)
else:
    raise SystemExit("MySQL did not become reachable in time")
PY

echo "Running database migrations..."
flask db upgrade

echo "Seeding mock data..."
python seed.py

echo "Starting Flask server..."
exec flask run --host=0.0.0.0 --port=5000
