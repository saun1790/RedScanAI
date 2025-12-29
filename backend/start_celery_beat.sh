#!/bin/bash
#
# Start Celery Beat (Scheduler) for OPT - OpenPenTest
# This script starts the Celery beat scheduler for periodic tasks
# (cleanup of zombie scans, old results, etc.)
#

cd "$(dirname "$0")"

echo "═══════════════════════════════════════════════════════════"
echo "  Starting Celery Beat - OPT OpenPenTest"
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

# Remove old beat schedule database
rm -f celerybeat-schedule.db

# Start Celery beat
python3 -m celery -A celery_app beat \
    --loglevel=info \
    --scheduler celery.beat:PersistentScheduler

