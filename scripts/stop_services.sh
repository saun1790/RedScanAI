#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔═══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║         Stopping OpenPentest Services                        ║${NC}"
echo -e "${BLUE}╚═══════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Stop Frontend (port 3000)
echo -e "${YELLOW}[1/3] Stopping Frontend (port 3000)...${NC}"
if lsof -ti:3000 > /dev/null 2>&1; then
    lsof -ti:3000 | xargs kill -9 2>/dev/null
    echo -e "${GREEN}✓ Frontend stopped${NC}"
else
    echo -e "${YELLOW}⚠ Frontend is not running${NC}"
fi
echo ""

# Stop Backend API (port 8000)
echo -e "${YELLOW}[2/3] Stopping Backend API (port 8000)...${NC}"
if lsof -ti:8000 > /dev/null 2>&1; then
    lsof -ti:8000 | xargs kill -9 2>/dev/null
    echo -e "${GREEN}✓ Backend API stopped${NC}"
else
    echo -e "${YELLOW}⚠ Backend API is not running${NC}"
fi
echo ""

# Stop Celery Workers
echo -e "${YELLOW}[3/3] Stopping Celery (Worker + Beat)...${NC}"
if pgrep -f "celery.*worker" > /dev/null; then
    pkill -9 -f "celery.*worker" 2>/dev/null
    echo -e "${GREEN}✓ Celery Worker stopped${NC}"
else
    echo -e "${YELLOW}⚠ Celery Worker is not running${NC}"
fi

if pgrep -f "celery.*beat" > /dev/null; then
    pkill -9 -f "celery.*beat" 2>/dev/null
    echo -e "${GREEN}✓ Celery Beat stopped${NC}"
else
    echo -e "${YELLOW}⚠ Celery Beat is not running${NC}"
fi
sleep 2
echo ""

# Final check
echo -e "${BLUE}═══════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}✓ All services stopped!${NC}"
echo ""
echo -e "${YELLOW}Note: Redis was not stopped (it may be used by other applications)${NC}"
echo -e "To stop Redis manually, run: ${YELLOW}brew services stop redis${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════════════${NC}"
