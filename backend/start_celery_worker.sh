#!/bin/bash
#
# Start Celery Worker for OPT - OpenPenTest
# This script starts the Celery worker that processes security scans
#

cd "$(dirname "$0")"

# Set PYTHONPATH to current directory
export PYTHONPATH=$(pwd):$PYTHONPATH

echo "═══════════════════════════════════════════════════════════"
echo "  Starting Celery Worker - OPT OpenPenTest"
echo "═══════════════════════════════════════════════════════════"
echo ""

# Check if Redis is running
if ! redis-cli ping > /dev/null 2>&1; then
    echo "[ERROR] Redis is not running!"
    echo "        Start Redis with: brew services start redis"
    exit 1
fi

echo "[✓] Redis is running"
echo ""

# Start Celery worker
# -A celery_app: Application module
# -l info: Log level
# --concurrency=2: Number of worker processes (2 scans in parallel)
# --max-tasks-per-child=50: Restart worker after 50 tasks (prevent memory leaks)
# -Q scans: Listen to 'scans' queue
# -n worker1@%h: Worker name

python3 -m celery -A celery_app worker \
    --loglevel=info \
    --concurrency=2 \
    --max-tasks-per-child=50 \
    --queues=scans \
    --hostname=worker1@%h

