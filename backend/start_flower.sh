#!/bin/bash
#
# Start Flower (Celery Monitoring Dashboard) for OPT - OpenPenTest
# Access at: http://localhost:5555
#

cd "$(dirname "$0")"

echo "═══════════════════════════════════════════════════════════"
echo "  Starting Flower Dashboard - OPT OpenPenTest"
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
echo "  Dashboard will be available at: http://localhost:5555"
echo ""

# Start Flower
celery -A celery_app flower \
    --port=5555 \
    --broker=redis://localhost:6379/0

