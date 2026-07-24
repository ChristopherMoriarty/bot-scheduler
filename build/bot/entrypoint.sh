#!/bin/sh
set -eu

mkdir -p /app/data

echo "Running database migrations..."
python -m alembic -c /app/app/database/migrations/alembic.ini upgrade head
echo "Migrations applied."

exec "$@"
