#!/bin/bash

# OpenPenTest Docker Quick Start Script
# This script helps you quickly deploy OpenPenTest using Docker

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Print colored message
print_msg() {
    echo -e "${GREEN}[OpenPenTest]${NC} $1"
}

print_warn() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

# Check if Docker is installed
check_docker() {
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi

    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi

    print_msg "Docker is installed ✓"
}

# Check if .env file exists
check_env() {
    if [ ! -f .env ]; then
        print_warn ".env file not found. Creating from .env.example..."
        cp .env.example .env

        # Generate secure keys
        print_info "Generating secure keys..."

        SECRET_KEY=$(openssl rand -hex 32)
        NEXTAUTH_SECRET=$(openssl rand -hex 32)
        ENCRYPTION_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" 2>/dev/null || echo "GENERATE_THIS_KEY")

        # Update .env file with generated keys
        if [[ "$OSTYPE" == "darwin"* ]]; then
            # macOS
            sed -i '' "s/your_secret_key_here_generate_with_openssl/$SECRET_KEY/" .env
            sed -i '' "s/your_nextauth_secret_here_generate_with_openssl/$NEXTAUTH_SECRET/" .env
            if [ "$ENCRYPTION_KEY" != "GENERATE_THIS_KEY" ]; then
                sed -i '' "s/your_encryption_key_here_generate_with_fernet/$ENCRYPTION_KEY/" .env
            fi
        else
            # Linux
            sed -i "s/your_secret_key_here_generate_with_openssl/$SECRET_KEY/" .env
            sed -i "s/your_nextauth_secret_here_generate_with_openssl/$NEXTAUTH_SECRET/" .env
            if [ "$ENCRYPTION_KEY" != "GENERATE_THIS_KEY" ]; then
                sed -i "s/your_encryption_key_here_generate_with_fernet/$ENCRYPTION_KEY/" .env
            fi
        fi

        print_msg ".env file created with generated keys ✓"
        print_warn "Please edit .env and update passwords before proceeding!"
        print_info "Press any key to continue..."
        read -n 1 -s
    else
        print_msg ".env file exists ✓"
    fi
}

# Build Docker images
build_images() {
    print_msg "Building Docker images (this may take 15-20 minutes on first run)..."
    docker-compose build
    print_msg "Docker images built successfully ✓"
}

# Start services
start_services() {
    print_msg "Starting all services..."
    
    # Check if using local or external database
    source .env 2>/dev/null
    
    if [ "$DB_HOST" == "mysql" ] || [ -z "$DB_HOST" ]; then
        print_info "Using LOCAL MySQL (Docker container)"
        docker-compose --profile local-db up -d
    else
        print_info "Using EXTERNAL MySQL: $DB_HOST"
        print_warn "Make sure your external database is configured and accessible!"
        docker-compose up -d
    fi
    
    print_msg "Services started ✓"
}

# Wait for services to be healthy
wait_for_services() {
    print_msg "Waiting for services to be ready..."

    # Load environment
    source .env 2>/dev/null

    # Wait for MySQL (only if using local container)
    if [ "$DB_HOST" == "mysql" ] || [ -z "$DB_HOST" ]; then
        print_info "Waiting for MySQL container..."
        timeout=60
        while ! docker-compose exec -T mysql mysqladmin ping -h localhost -u root -p${MYSQL_ROOT_PASSWORD:-root123} --silent &> /dev/null; do
            timeout=$((timeout - 1))
            if [ $timeout -le 0 ]; then
                print_error "MySQL failed to start"
                exit 1
            fi
            sleep 1
        done
        print_msg "MySQL container is ready ✓"
    else
        print_info "Using external MySQL at $DB_HOST - skipping container check"
        print_warn "Make sure your external database is running and accessible!"
    fi

    # Wait for backend
    print_info "Waiting for Backend API..."
    timeout=60
    while ! curl -f http://localhost:8000/health &> /dev/null; do
        timeout=$((timeout - 1))
        if [ $timeout -le 0 ]; then
            print_error "Backend failed to start"
            docker-compose logs backend
            exit 1
        fi
        sleep 1
    done
    print_msg "Backend is ready ✓"

    # Wait for frontend
    print_info "Waiting for Frontend..."
    timeout=60
    while ! curl -f http://localhost:3000 &> /dev/null; do
        timeout=$((timeout - 1))
        if [ $timeout -le 0 ]; then
            print_error "Frontend failed to start"
            docker-compose logs frontend
            exit 1
        fi
        sleep 1
    done
    print_msg "Frontend is ready ✓"
}

# Display access information
show_info() {
    # Load environment
    source .env 2>/dev/null
    
    echo ""
    echo -e "${GREEN}╔════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║          OpenPenTest is now running!               ║${NC}"
    echo -e "${GREEN}╚════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo -e "  ${BLUE}Frontend:${NC}    http://localhost:3000"
    echo -e "  ${BLUE}API Docs:${NC}    http://localhost:8000/docs"
    echo -e "  ${BLUE}Health:${NC}      http://localhost:8000/health"
    echo ""
    
    if [ "$DB_HOST" == "mysql" ] || [ -z "$DB_HOST" ]; then
        echo -e "  ${BLUE}Database:${NC}    MySQL container (local)"
    else
        echo -e "  ${BLUE}Database:${NC}    External MySQL at ${DB_HOST}:${DB_PORT:-3306}"
    fi
    echo ""
    echo -e "  ${YELLOW}Default Credentials:${NC}"
    echo -e "    Email:    admin@openpentest.com"
    echo -e "    Password: admin123"
    echo ""
    echo -e "  ${RED}⚠️  Change the default password immediately!${NC}"
    echo ""
    echo -e "  ${GREEN}Useful Commands:${NC}"
    echo -e "    View logs:        ${BLUE}docker-compose logs -f${NC}"
    echo -e "    Stop services:    ${BLUE}docker-compose down${NC}"
    echo -e "    Restart:          ${BLUE}docker-compose restart${NC}"
    echo -e "    Check status:     ${BLUE}docker-compose ps${NC}"
    echo ""
}

# Main execution
main() {
    echo -e "${GREEN}"
    echo "╔═══════════════════════════════════════════════════════╗"
    echo "║                                                       ║"
    echo "║              OpenPenTest Docker Setup                 ║"
    echo "║                                                       ║"
    echo "╚═══════════════════════════════════════════════════════╝"
    echo -e "${NC}"

    # Change to docker directory
    cd "$(dirname "$0")"

    # Run checks and setup
    check_docker
    check_env
    build_images
    start_services
    wait_for_services
    show_info
}

# Run main function
main
