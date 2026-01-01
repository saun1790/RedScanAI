#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Project root directory (go up one level from scripts/)
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"

echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║         Restarting OpenPentest Services                      ║${NC}"
echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Parse arguments
RESTART_BACKEND=false
RESTART_FRONTEND=false
RESTART_CELERY=false
RESTART_ALL=true
MODE="${NODE_ENV:-development}"

while [[ $# -gt 0 ]]; do
    case $1 in
        --backend|-b)
            RESTART_BACKEND=true
            RESTART_ALL=false
            shift
            ;;
        --frontend|-f)
            RESTART_FRONTEND=true
            RESTART_ALL=false
            shift
            ;;
        --celery|-c)
            RESTART_CELERY=true
            RESTART_ALL=false
            shift
            ;;
        --production|-p)
            MODE="production"
            shift
            ;;
        --help|-h)
            echo -e "${YELLOW}Usage:${NC} $0 [options]"
            echo ""
            echo -e "${YELLOW}Options:${NC}"
            echo "  -b, --backend      Restart only Backend API (uvicorn)"
            echo "  -f, --frontend     Restart only Frontend (Next.js)"
            echo "  -c, --celery       Restart only Celery (Worker + Beat)"
            echo "  -p, --production   Run in production mode"
            echo "  -h, --help         Show this help message"
            echo ""
            echo "If no options are provided, ALL services will be restarted."
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            exit 1
            ;;
    esac
done

# If restarting all, set all flags to true
if $RESTART_ALL; then
    RESTART_BACKEND=true
    RESTART_FRONTEND=true
    RESTART_CELERY=true
fi

# =========================================================================
# STOP PHASE
# =========================================================================
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${YELLOW}                    STOPPING SERVICES                           ${NC}"
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

if $RESTART_FRONTEND; then
    echo -e "${YELLOW}[STOP] Frontend (port 3000)...${NC}"
    if lsof -ti:3000 > /dev/null 2>&1; then
        lsof -ti:3000 | xargs kill -9 2>/dev/null
        echo -e "${GREEN}  ✓ Frontend stopped${NC}"
    else
        echo -e "${BLUE}  - Frontend was not running${NC}"
    fi
fi

if $RESTART_BACKEND; then
    echo -e "${YELLOW}[STOP] Backend API (port 8000)...${NC}"
    if lsof -ti:8000 > /dev/null 2>&1; then
        lsof -ti:8000 | xargs kill -9 2>/dev/null
        echo -e "${GREEN}  ✓ Backend stopped${NC}"
    else
        echo -e "${BLUE}  - Backend was not running${NC}"
    fi
fi

if $RESTART_CELERY; then
    echo -e "${YELLOW}[STOP] Celery (Worker + Beat)...${NC}"
    if pgrep -f "celery" > /dev/null; then
        pkill -9 -f "celery" 2>/dev/null
        echo -e "${GREEN}  ✓ Celery stopped${NC}"
    else
        echo -e "${BLUE}  - Celery was not running${NC}"
    fi
fi

echo ""
echo -e "${YELLOW}Waiting for ports to be released...${NC}"
sleep 3
echo ""

# =========================================================================
# START PHASE
# =========================================================================
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}                    STARTING SERVICES                           ${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Check Redis first
echo -e "${YELLOW}[CHECK] Redis...${NC}"
if redis-cli ping > /dev/null 2>&1; then
    echo -e "${GREEN}  ✓ Redis is running${NC}"
else
    echo -e "${RED}  ✗ Redis is not running!${NC}"
    echo -e "${YELLOW}    Start with: brew services start redis${NC}"
    exit 1
fi
echo ""

if $RESTART_BACKEND; then
    echo -e "${YELLOW}[START] Backend API (port 8000)...${NC}"
    cd "$BACKEND_DIR"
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
    echo -e "${GREEN}  ✓ Backend started (PID: $BACKEND_PID)${NC}"
    echo -e "    Logs: $BACKEND_DIR/logs/uvicorn.log"
fi

if $RESTART_CELERY; then
    echo -e "${YELLOW}[START] Celery Worker...${NC}"
    cd "$BACKEND_DIR"
    nohup "$BACKEND_DIR/venv/bin/python" -m celery -A celery_app worker \
        --loglevel=info \
        --concurrency=2 \
        > "$BACKEND_DIR/logs/celery_worker.log" 2>&1 &
    CELERY_PID=$!
    echo -e "${GREEN}  ✓ Celery Worker started (PID: $CELERY_PID)${NC}"
    echo -e "    Logs: $BACKEND_DIR/logs/celery_worker.log"

    echo -e "${YELLOW}[START] Celery Beat (scheduler)...${NC}"
    cd "$BACKEND_DIR"
    nohup "$BACKEND_DIR/venv/bin/python" -m celery -A celery_app beat \
        --loglevel=info \
        > "$BACKEND_DIR/logs/celery_beat.log" 2>&1 &
    CELERY_BEAT_PID=$!
    echo -e "${GREEN}  ✓ Celery Beat started (PID: $CELERY_BEAT_PID)${NC}"
    echo -e "    Logs: $BACKEND_DIR/logs/celery_beat.log"
fi

if $RESTART_FRONTEND; then
    echo -e "${YELLOW}[START] Frontend (port 3000)...${NC}"
    cd "$FRONTEND_DIR"
    if [ "$MODE" = "production" ]; then
        echo -e "${BLUE}  Mode: Production (optimized build)${NC}"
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
    echo -e "${GREEN}  ✓ Frontend started (PID: $FRONTEND_PID)${NC}"
    echo -e "    Logs: $BACKEND_DIR/logs/frontend.log"
fi

echo ""
echo -e "${YELLOW}Waiting for services to initialize...${NC}"
sleep 4

# =========================================================================
# VERIFICATION
# =========================================================================
echo ""
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${CYAN}                    SERVICE STATUS                              ${NC}"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Check Backend
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Backend API:     http://localhost:8000${NC}"
else
    echo -e "${RED}✗ Backend API:     Not responding${NC}"
fi

# Check Frontend  
if lsof -ti:3000 > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Frontend:        http://localhost:3000${NC}"
else
    echo -e "${RED}✗ Frontend:        Not running${NC}"
fi

# Check Celery
CELERY_COUNT=$(pgrep -f "celery" | wc -l | tr -d ' ')
if [ "$CELERY_COUNT" -gt 0 ]; then
    echo -e "${GREEN}✓ Celery Workers:  $CELERY_COUNT processes${NC}"
else
    echo -e "${RED}✗ Celery Workers:  Not running${NC}"
fi

# Check Redis
if redis-cli ping > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Redis:           Running${NC}"
else
    echo -e "${RED}✗ Redis:           Not running${NC}"
fi

echo ""
echo -e "${CYAN}═══════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}          ✓ Restart complete!${NC}"
echo -e "${CYAN}═══════════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "${YELLOW}Quick commands:${NC}"
echo -e "  Logs Backend:  ${BLUE}tail -f $BACKEND_DIR/logs/uvicorn.log${NC}"
echo -e "  Logs Celery:   ${BLUE}tail -f $BACKEND_DIR/logs/celery_worker.log${NC}"
echo -e "  Logs Frontend: ${BLUE}tail -f $BACKEND_DIR/logs/frontend.log${NC}"
echo ""
