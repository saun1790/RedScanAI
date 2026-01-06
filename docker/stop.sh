#!/bin/bash

# OpenPenTest Docker Stop Script

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_msg() {
    echo -e "${GREEN}[OpenPenTest]${NC} $1"
}

print_warn() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Change to docker directory
cd "$(dirname "$0")"

echo -e "${YELLOW}Stopping OpenPenTest services...${NC}"
echo ""

# Stop services
docker-compose down

print_msg "All services stopped ✓"
echo ""
echo -e "  ${GREEN}To restart:${NC} ./start.sh or docker-compose up -d"
echo -e "  ${YELLOW}To remove all data:${NC} docker-compose down -v"
echo ""
