.PHONY: help build up down restart logs ps clean setup generate-keys

# Default target
help:
	@echo "OpenPenTest Docker Commands:"
	@echo ""
	@echo "  make setup        - Complete first-time setup (build + start)"
	@echo "  make generate-keys - Generate security keys (view only)"
	@echo "  make save-keys    - Generate and save keys to .env"
	@echo "  make build        - Build all Docker images"
	@echo "  make up           - Start all services"
	@echo "  make down         - Stop all services"
	@echo "  make restart      - Restart all services"
	@echo "  make logs         - View logs (all services)"
	@echo "  make ps           - Show running containers"
	@echo "  make clean        - Stop and remove all containers and volumes"
	@echo "  make health       - Check service health"
	@echo "  make backend      - View backend logs"
	@echo "  make frontend     - View frontend logs"
	@echo "  make celery       - View Celery logs"
	@echo "  make db-backup    - Backup MySQL database"
	@echo "  make db-shell     - Open MySQL shell"
	@echo ""

# First-time setup
setup:
	@./start.sh

# Generate security keys (view only)
generate-keys:
	@./generate-keys.sh

# Generate and save keys to .env
save-keys:
	@./generate-keys.sh --save

# Build images
build:
	@echo "Building Docker images..."
	@docker-compose build

# Start services
up:
	@echo "Starting services..."
	@docker-compose up -d
	@echo "Services started!"
	@echo "Frontend: http://localhost:3000"
	@echo "API Docs: http://localhost:8000/docs"

# Stop services
down:
	@echo "Stopping services..."
	@docker-compose down

# Restart services
restart:
	@echo "Restarting services..."
	@docker-compose restart

# View logs
logs:
	@docker-compose logs -f

# Show running containers
ps:
	@docker-compose ps

# Clean everything (WARNING: removes volumes)
clean:
	@echo "WARNING: This will remove all containers, networks, and volumes!"
	@read -p "Are you sure? (y/N): " confirm && [ "$$confirm" = "y" ] || exit 1
	@docker-compose down -v
	@echo "Cleaned!"

# Health check
health:
	@echo "Checking service health..."
	@curl -s http://localhost:8000/health | python3 -m json.tool || echo "Backend not responding"

# View backend logs
backend:
	@docker-compose logs -f backend

# View frontend logs
frontend:
	@docker-compose logs -f frontend

# View Celery logs
celery:
	@docker-compose logs -f celery

# Backup database
db-backup:
	@echo "Backing up database..."
	@docker-compose exec mysql mysqldump -u openpentest -popenpentest123 openpentest > backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "Backup saved to backup_$$(date +%Y%m%d_%H%M%S).sql"

# Open MySQL shell
db-shell:
	@docker-compose exec mysql mysql -u openpentest -popenpentest123 openpentest

# Rebuild and restart a specific service
rebuild-backend:
	@docker-compose build backend
	@docker-compose up -d backend

rebuild-frontend:
	@docker-compose build frontend
	@docker-compose up -d frontend
