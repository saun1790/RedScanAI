#!/bin/bash

#===============================================================================
# OWASP Security Auditor - Docker Deployment Script
# Automated deployment with Docker Compose
#===============================================================================

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Banner
echo -e "${CYAN}"
cat << "EOF"
╔═══════════════════════════════════════════════════════════════════╗
║           OWASP SECURITY AUDITOR - DOCKER DEPLOYMENT            ║
║                         Version 4.0                              ║
╚═══════════════════════════════════════════════════════════════════╝
EOF
echo -e "${NC}"

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo -e "${RED}[!] Docker is not installed. Please install Docker first.${NC}"
    echo "Visit: https://docs.docker.com/get-docker/"
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo -e "${RED}[!] Docker Compose is not installed. Please install Docker Compose first.${NC}"
    echo "Visit: https://docs.docker.com/compose/install/"
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo -e "${YELLOW}[!] .env file not found. Creating from .env.example...${NC}"
    cp .env.example .env
    echo -e "${GREEN}[✓] Created .env file${NC}"
    echo -e "${YELLOW}[!] Please edit .env file and configure your settings before deploying${NC}"
    echo -e "${CYAN}    Especially important:${NC}"
    echo -e "${CYAN}    - SECRET_KEY${NC}"
    echo -e "${CYAN}    - NEXTAUTH_SECRET${NC}"
    echo -e "${CYAN}    - DB_PASSWORD${NC}"
    echo -e "${CYAN}    - AI API keys (if using AI features)${NC}"
    echo ""
    read -p "Press Enter to continue after editing .env, or Ctrl+C to exit..."
fi

# Load environment variables
source .env

echo -e "${CYAN}[*] Deployment Configuration:${NC}"
echo -e "  Environment: ${ENVIRONMENT:-development}"
echo -e "  Frontend URL: ${NEXT_PUBLIC_FRONTEND_URL:-http://localhost:3000}"
echo -e "  Backend API: ${NEXT_PUBLIC_API_URL:-http://localhost:8000}"
echo -e "  Database: PostgreSQL"
echo -e "  AI Analysis: ${AI_ANALYSIS_ENABLED:-true}"
echo ""

# Ask user what to do
echo -e "${CYAN}[?] What would you like to do?${NC}"
echo "  1. Deploy all services (fresh install)"
echo "  2. Start existing services"
echo "  3. Stop all services"
echo "  4. Rebuild and restart"
echo "  5. View logs"
echo "  6. Remove all (including data)"
echo "  7. Exit"
echo ""
read -p "Enter choice [1-7]: " choice

case $choice in
    1)
        echo -e "${GREEN}[*] Deploying all services...${NC}"

        # Generate secrets if not set
        if [ "$SECRET_KEY" == "your-super-secret-key-change-in-production-min-32-chars" ]; then
            echo -e "${YELLOW}[!] Generating random SECRET_KEY...${NC}"
            SECRET_KEY=$(openssl rand -hex 32)
            sed -i.bak "s/SECRET_KEY=.*/SECRET_KEY=$SECRET_KEY/" .env
        fi

        if [ "$NEXTAUTH_SECRET" == "your-nextauth-secret-change-in-production-min-32-chars" ]; then
            echo -e "${YELLOW}[!] Generating random NEXTAUTH_SECRET...${NC}"
            NEXTAUTH_SECRET=$(openssl rand -hex 32)
            sed -i.bak "s/NEXTAUTH_SECRET=.*/NEXTAUTH_SECRET=$NEXTAUTH_SECRET/" .env
        fi

        # Build and start services
        docker-compose -f docker/docker-compose.yml build --no-cache
        docker-compose -f docker/docker-compose.yml up -d

        echo -e "${GREEN}[✓] Services deployed successfully!${NC}"
        echo ""
        echo -e "${CYAN}[*] Waiting for services to be ready...${NC}"
        sleep 10

        # Run database migrations (if frontend uses Prisma)
        echo -e "${CYAN}[*] Running database migrations...${NC}"
        docker-compose -f docker/docker-compose.yml exec frontend npx prisma db push || true

        echo ""
        echo -e "${GREEN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
        echo -e "${GREEN}║                   DEPLOYMENT SUCCESSFUL! 🎉                      ║${NC}"
        echo -e "${GREEN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
        echo ""
        echo -e "${CYAN}Access the application:${NC}"
        echo -e "  Frontend:  ${GREEN}http://localhost:3000${NC}"
        echo -e "  API:       ${GREEN}http://localhost:8000${NC}"
        echo -e "  API Docs:  ${GREEN}http://localhost:8000/docs${NC}"
        echo -e "  Database:  ${GREEN}localhost:5432${NC} (Adminer: http://localhost:8081)"
        echo ""
        echo -e "${YELLOW}Default admin account:${NC}"
        echo -e "  Create your first user through the web interface"
        echo ""
        ;;

    2)
        echo -e "${GREEN}[*] Starting services...${NC}"
        docker-compose -f docker/docker-compose.yml start
        echo -e "${GREEN}[✓] Services started${NC}"
        ;;

    3)
        echo -e "${YELLOW}[*] Stopping services...${NC}"
        docker-compose -f docker/docker-compose.yml stop
        echo -e "${GREEN}[✓] Services stopped${NC}"
        ;;

    4)
        echo -e "${YELLOW}[*] Rebuilding and restarting services...${NC}"
        docker-compose -f docker/docker-compose.yml down
        docker-compose -f docker/docker-compose.yml build --no-cache
        docker-compose up -d
        echo -e "${GREEN}[✓] Services rebuilt and restarted${NC}"
        ;;

    5)
        echo -e "${CYAN}[*] Showing logs (Ctrl+C to exit)...${NC}"
        docker-compose -f docker/docker-compose.yml logs -f
        ;;

    6)
        echo -e "${RED}[!] WARNING: This will remove all containers, volumes, and data!${NC}"
        read -p "Are you sure? Type 'yes' to confirm: " confirm
        if [ "$confirm" == "yes" ]; then
            echo -e "${YELLOW}[*] Removing all services and data...${NC}"
            docker-compose -f docker/docker-compose.yml down -v
            docker volume rm owasp-auditor-postgres-data owasp-auditor-redis-data owasp-auditor-scan-results 2>/dev/null || true
            echo -e "${GREEN}[✓] All services and data removed${NC}"
        else
            echo -e "${CYAN}[*] Cancelled${NC}"
        fi
        ;;

    7)
        echo -e "${CYAN}[*] Exiting...${NC}"
        exit 0
        ;;

    *)
        echo -e "${RED}[!] Invalid choice${NC}"
        exit 1
        ;;
esac

echo ""
echo -e "${CYAN}[*] Useful commands:${NC}"
echo -e "  View logs:           ${GREEN}docker-compose -f docker/docker-compose.yml logs -f${NC}"
echo -e "  View specific logs:  ${GREEN}docker-compose -f docker/docker-compose.yml logs -f backend${NC}"
echo -e "  Restart service:     ${GREEN}docker-compose -f docker/docker-compose.yml restart backend${NC}"
echo -e "  Shell access:        ${GREEN}docker-compose -f docker/docker-compose.yml exec backend bash${NC}"
echo -e "  Stop all:            ${GREEN}docker-compose -f docker/docker-compose.yml stop${NC}"
echo -e "  Remove all:          ${GREEN}docker-compose -f docker/docker-compose.yml down${NC}"
echo ""
