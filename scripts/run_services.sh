#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔═══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║         Starting OpenPentest Services                        ║${NC}"
echo -e "${BLUE}╚═══════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Project root directory (go up one level from scripts/)
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"

# Check if Redis is running
echo -e "${YELLOW}[1/4] Checking Redis...${NC}"
if redis-cli ping > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Redis is already running${NC}"
else
    echo -e "${RED}✗ Redis is not running. Please start Redis first:${NC}"
    echo -e "${YELLOW}  brew services start redis${NC}"
    echo -e "${YELLOW}  Or: redis-server &${NC}"
    exit 1
fi
echo ""

# Start Backend API (uvicorn)
echo -e "${YELLOW}[2/4] Starting Backend API (port 8000)...${NC}"
cd "$BACKEND_DIR"
if lsof -ti:8000 > /dev/null 2>&1; then
    echo -e "${YELLOW}⚠ Port 8000 is already in use. Killing existing process...${NC}"
    lsof -ti:8000 | xargs kill -9 2>/dev/null
    sleep 2
fi

nohup "$BACKEND_DIR/venv/bin/python" -m uvicorn api_server:app \
    --host 0.0.0.0 \
    --port 8000 \
    --reload \
    --app-dir "$BACKEND_DIR" \
    > "$BACKEND_DIR/logs/uvicorn.log" 2>&1 &

BACKEND_PID=$!
echo -e "${GREEN}✓ Backend API started (PID: $BACKEND_PID)${NC}"
echo -e "  Logs: ${BACKEND_DIR}/logs/uvicorn.log"
echo ""

# Start Celery Worker
echo -e "${YELLOW}[3/5] Starting Celery Worker...${NC}"
# Kill any existing celery processes (including system-wide)
pkill -9 -f "celery" 2>/dev/null
sleep 3

cd "$BACKEND_DIR"
nohup "$BACKEND_DIR/venv/bin/python" -m celery -A celery_app worker \
    --loglevel=info \
    --concurrency=2 \
    > "$BACKEND_DIR/logs/celery_worker.log" 2>&1 &

CELERY_PID=$!
echo -e "${GREEN}✓ Celery Worker started (PID: $CELERY_PID)${NC}"
echo -e "  Logs: ${BACKEND_DIR}/logs/celery_worker.log"
echo ""

# Start Celery Beat (scheduler for periodic tasks like zombie cleanup)
echo -e "${YELLOW}[4/5] Starting Celery Beat (scheduler)...${NC}"
cd "$BACKEND_DIR"
nohup "$BACKEND_DIR/venv/bin/python" -m celery -A celery_app beat \
    --loglevel=info \
    > "$BACKEND_DIR/logs/celery_beat.log" 2>&1 &

CELERY_BEAT_PID=$!
echo -e "${GREEN}✓ Celery Beat started (PID: $CELERY_BEAT_PID)${NC}"
echo -e "  Logs: ${BACKEND_DIR}/logs/celery_beat.log"
echo -e "  ${BLUE}(Runs zombie cleanup every 30 min)${NC}"
echo ""

# Start Frontend (Next.js)
echo -e "${YELLOW}[5/5] Starting Frontend (port 3000)...${NC}"
cd "$FRONTEND_DIR"
if lsof -ti:3000 > /dev/null 2>&1; then
    echo -e "${YELLOW}⚠ Port 3000 is already in use. Killing existing process...${NC}"
    lsof -ti:3000 | xargs kill -9 2>/dev/null
    sleep 2
fi

nohup npm run dev > "$BACKEND_DIR/logs/frontend.log" 2>&1 &
FRONTEND_PID=$!
echo -e "${GREEN}✓ Frontend started (PID: $FRONTEND_PID)${NC}"
echo -e "  Logs: ${BACKEND_DIR}/logs/frontend.log"
echo ""

# Wait for services to start
echo -e "${YELLOW}Waiting for services to initialize...${NC}"
sleep 5

# Check if services are running
echo ""
echo -e "${BLUE}═══════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}✓ All services started successfully!${NC}"
echo ""
echo -e "${BLUE}Services:${NC}"
echo -e "  🌐 Frontend:    ${GREEN}http://localhost:3000${NC}"
echo -e "  🔌 Backend API: ${GREEN}http://localhost:8000${NC}"
echo -e "  📚 API Docs:    ${GREEN}http://localhost:8000/docs${NC}"
echo -e "  ⚙️  Celery:      Running in background (worker + beat scheduler)"
echo -e "  🔴 Redis:       Running"
echo ""
echo -e "${YELLOW}Process IDs:${NC}"
echo -e "  Backend:  $BACKEND_PID"
echo -e "  Celery:   $CELERY_PID"
echo -e "  Frontend: $FRONTEND_PID"
echo ""
echo -e "${BLUE}To stop all services, run:${NC}"
echo -e "  ${YELLOW}./stop_services.sh${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════════════${NC}"
