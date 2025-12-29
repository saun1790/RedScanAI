#!/bin/bash
#
# Restart Celery Worker - Kills old workers and starts fresh
# Use this script to ensure no old workers are running
#

cd "$(dirname "$0")"

echo "═══════════════════════════════════════════════════════════"
echo "  Restarting Celery Worker - OPT OpenPenTest"
echo "═══════════════════════════════════════════════════════════"
echo ""

# Kill any existing Celery workers
echo "[*] Stopping existing Celery workers..."
pkill -9 -f "celery -A celery_app" 2>/dev/null
sleep 2

# Verify all stopped
CELERY_COUNT=$(ps aux | grep "celery -A celery_app" | grep -v grep | wc -l)
if [ $CELERY_COUNT -gt 0 ]; then
    echo "[!] Warning: Some Celery processes still running"
    ps aux | grep "celery -A celery_app" | grep -v grep
else
    echo "[✓] All Celery workers stopped"
fi

echo ""

# Check if Redis is running
if ! redis-cli ping > /dev/null 2>&1; then
    echo "[ERROR] Redis is not running!"
    echo "        Start Redis with: brew services start redis"
    exit 1
fi

echo "[✓] Redis is running"
echo ""

# Start new worker
echo "[*] Starting new Celery worker..."
nohup python3 -m celery -A celery_app worker \
    --loglevel=info \
    --concurrency=4 \
    --queues=scans \
    --hostname=worker1@%h > logs/celery_worker.log 2>&1 &

sleep 3

# Verify started
CELERY_COUNT=$(ps aux | grep "python3 -m celery -A celery_app" | grep -v grep | wc -l)
if [ $CELERY_COUNT -gt 0 ]; then
    echo "[✓] Celery worker started successfully"
    echo ""
    echo "To check logs:"
    echo "  tail -f logs/celery_worker.log"
    echo ""
    echo "To check worker status:"
    echo "  celery -A celery_app inspect active"
else
    echo "[ERROR] Failed to start Celery worker"
    echo "Check logs: cat logs/celery_worker.log"
    exit 1
fi
