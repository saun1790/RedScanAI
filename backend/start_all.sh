#!/bin/bash
#
# Start ALL services for OPT - OpenPenTest
# This script starts Redis, Celery Worker, Celery Beat, Flower, and FastAPI backend
#

cd "$(dirname "$0")"

# Set PYTHONPATH to current directory
export PYTHONPATH=$(pwd):$PYTHONPATH

echo "╔═══════════════════════════════════════════════════════════╗"
echo "║      OPT - OpenPenTest Complete Stack Startup             ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""

# Function to check if a process is running
is_running() {
    pgrep -f "$1" > /dev/null 2>&1
}

# Function to stop all services
cleanup() {
    echo ""
    echo "Shutting down services..."
    pkill -f "celery.*worker"
    pkill -f "celery.*beat"
    pkill -f "celery.*flower"
    pkill -f "uvicorn.*api_server"
    echo "All services stopped."
    exit 0
}

# Trap Ctrl+C
trap cleanup INT TERM

# 1. Start Redis (if not running)
echo "[1/5] Checking Redis..."
if brew services list | grep redis | grep started > /dev/null; then
    echo "      [✓] Redis already running"
else
    echo "      Starting Redis..."
    brew services start redis
    sleep 2
    echo "      [✓] Redis started"
fi
echo ""

# 2. Start Celery Worker
echo "[2/5] Starting Celery Worker..."
if is_running "celery.*worker"; then
    echo "      [!] Celery worker already running. Restarting..."
    pkill -f "celery.*worker"
    sleep 2
fi
celery -A celery_app worker \
    --loglevel=info \
    --concurrency=2 \
    --max-tasks-per-child=50 \
    --queues=scans \
    --hostname=worker1@%h \
    --detach \
    --pidfile=celery_worker.pid \
    --logfile=logs/celery_worker.log

echo "      [✓] Celery Worker started (PID: $(cat celery_worker.pid))"
echo ""

# 3. Start Celery Beat
echo "[3/5] Starting Celery Beat (Scheduler)..."
if is_running "celery.*beat"; then
    echo "      [!] Celery beat already running. Restarting..."
    pkill -f "celery.*beat"
    sleep 2
fi
rm -f celerybeat-schedule.db
celery -A celery_app beat \
    --loglevel=info \
    --scheduler celery.beat:PersistentScheduler \
    --detach \
    --pidfile=celery_beat.pid \
    --logfile=logs/celery_beat.log

echo "      [✓] Celery Beat started (PID: $(cat celery_beat.pid))"
echo ""

# 4. Start Flower Dashboard
echo "[4/5] Starting Flower Dashboard..."
if is_running "celery.*flower"; then
    echo "      [!] Flower already running. Restarting..."
    pkill -f "celery.*flower"
    sleep 2
fi
celery -A celery_app flower \
    --port=5555 \
    --broker=redis://localhost:6379/0 \
    --detach \
    --logfile=logs/flower.log

sleep 2
echo "      [✓] Flower started at http://localhost:5555"
echo ""

# 5. Start FastAPI Backend
echo "[5/5] Starting FastAPI Backend..."
if is_running "uvicorn.*api_server"; then
    echo "      [!] FastAPI already running. Restarting..."
    pkill -f "uvicorn.*api_server"
    sleep 2
fi

# Start in background
nohup python3 api_server.py > logs/api_server.log 2>&1 &
API_PID=$!
echo $API_PID > api_server.pid

sleep 3
if ps -p $API_PID > /dev/null; then
    echo "      [✓] FastAPI Backend started (PID: $API_PID) at http://localhost:8000"
else
    echo "      [✗] Failed to start FastAPI Backend"
    exit 1
fi

echo ""
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║           ALL SERVICES RUNNING SUCCESSFULLY               ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""
echo "  FastAPI Backend:   http://localhost:8000"
echo "  API Documentation: http://localhost:8000/docs"
echo "  Flower Dashboard:  http://localhost:5555"
echo ""
echo "  Logs directory:    ./logs/"
echo ""
echo "  Press Ctrl+C to stop all services"
echo ""

# Keep script running and wait for Ctrl+C
while true; do
    sleep 1
done
