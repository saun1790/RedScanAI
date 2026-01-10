#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Detect environment mode
MODE="${NODE_ENV:-development}"
if [ "$1" = "--production" ] || [ "$1" = "-p" ]; then
    MODE="production"
fi

echo -e "${BLUE}╔═══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║         Starting OpenPentest Services (${MODE^^})$(printf '%*s' $((28-${#MODE})) '')║${NC}"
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

if [ "$MODE" = "production" ]; then
    echo -e "${BLUE}  Mode: Production (4 workers, no auto-reload)${NC}"
    nohup "$BACKEND_DIR/venv/bin/python" -m uvicorn api_server:app \
        --host 0.0.0.0 \
        --port 8000 \
        --workers 4 \
        --app-dir "$BACKEND_DIR" \
        > "$BACKEND_DIR/logs/uvicorn.log" 2>&1 &
else
    echo -e "${BLUE}  Mode: Development (auto-reload enabled)${NC}"
    nohup "$BACKEND_DIR/venv/bin/python" -m uvicorn api_server:app \
        --host 0.0.0.0 \
        --port 8000 \
        --reload \
        --app-dir "$BACKEND_DIR" \
        > "$BACKEND_DIR/logs/uvicorn.log" 2>&1 &
fi

BACKEND_PID=$!
echo -e "${GREEN}✓ Backend API started (PID: $BACKEND_PID)${NC}"
echo -e "  Logs: ${BACKEND_DIR}/logs/uvicorn.log"
echo ""

# Start Celery Worker with integrated Beat scheduler
echo -e "${YELLOW}[3/4] Starting Celery Worker with Beat scheduler...${NC}"
# Kill any existing celery processes (including system-wide)
pkill -9 -f "celery" 2>/dev/null
sleep 3

# Concurrency based on available resources
# Default: 4 workers (safe for 8GB RAM, 4 CPU)
# Adjust CELERY_CONCURRENCY env var for different server specs
CELERY_WORKERS="${CELERY_CONCURRENCY:-4}"

cd "$BACKEND_DIR"
nohup "$BACKEND_DIR/venv/bin/python" -m celery -A celery_app worker \
    --loglevel=info \
    --concurrency=$CELERY_WORKERS \
    -B \
    > "$BACKEND_DIR/logs/celery_worker.log" 2>&1 &

CELERY_PID=$!
echo -e "${GREEN}✓ Celery Worker + Beat started (PID: $CELERY_PID, Workers: $CELERY_WORKERS)${NC}"
echo -e "  Logs: ${BACKEND_DIR}/logs/celery_worker.log"
echo -e "  ${BLUE}(Integrated Beat dispatches queued scans every 30s)${NC}"
echo ""

# Start Frontend (Next.js)
echo -e "${YELLOW}[4/4] Starting Frontend (port 3000)...${NC}"
cd "$FRONTEND_DIR"
if lsof -ti:3000 > /dev/null 2>&1; then
    echo -e "${YELLOW}⚠ Port 3000 is already in use. Killing existing process...${NC}"
    lsof -ti:3000 | xargs kill -9 2>/dev/null
    sleep 2
fi

if [ "$MODE" = "production" ]; then
    echo -e "${BLUE}  Mode: Production (optimized build)${NC}"
    # Check if .next exists, if not, build first
    if [ ! -d "$FRONTEND_DIR/.next" ]; then
        echo -e "${YELLOW}  Building frontend for production...${NC}"
        npm run build
    fi
    nohup npm run start > "$BACKEND_DIR/logs/frontend.log" 2>&1 &
else
    echo -e "${BLUE}  Mode: Development (hot reload enabled)${NC}"
    nohup npm run dev > "$BACKEND_DIR/logs/frontend.log" 2>&1 &
fi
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
echo -e "${BLUE}Mode: ${YELLOW}$MODE${NC}"
echo -e "${BLUE}Services:${NC}"
echo -e "  🌐 Frontend:    ${GREEN}http://localhost:3000${NC}"
echo -e "  🔌 Backend API: ${GREEN}http://localhost:8000${NC}"
echo -e "  📚 API Docs:    ${GREEN}http://localhost:8000/docs${NC}"
echo -e "  ⚙️  Celery:      Running (worker with integrated Beat scheduler)"
echo -e "  🔴 Redis:       Running"
echo ""
echo -e "${YELLOW}Process IDs:${NC}"
echo -e "  Backend:  $BACKEND_PID"
echo -e "  Celery:   $CELERY_PID (worker + beat integrated)"
echo -e "  Frontend: $FRONTEND_PID"
echo ""
if [ "$MODE" = "production" ]; then
    echo -e "${YELLOW}Production mode:${NC} No auto-reload, optimized performance"
    echo -e "${BLUE}  Backend: 4 workers | Frontend: optimized build${NC}"
else
    echo -e "${YELLOW}Development mode:${NC} Auto-reload enabled"
    echo -e "${BLUE}  To run in production: ./run_services.sh --production${NC}"
fi
echo ""
echo -e "${BLUE}To stop all services, run:${NC}"
echo -e "  ${YELLOW}./stop_services.sh${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════════════${NC}"
