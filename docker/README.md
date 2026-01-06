# OpenPenTest - Docker Deployment

Complete Docker setup for OpenPenTest with all dependencies, tools, and services.

## 📦 What's Included

- **Backend (FastAPI)**: Python API with all security tools pre-installed (Ubuntu 22.04 base - lightweight)
- **Frontend (Next.js)**: React-based web interface
- **MySQL 8.0** (Optional): Local database with automatic schema initialization
- **Redis**: Cache and Celery message broker
- **Celery Worker**: Background task processor for scans

## 🗄️ Database Options

### Option 1: Local MySQL (Docker Container)

Use the included MySQL container for easy setup:

```bash
# Start with local MySQL
docker-compose --profile local-db up -d
```

### Option 2: External MySQL (Recommended for Production)

Connect to an external MySQL server:

1. Edit `.env` and set your external MySQL server:
```env
DB_HOST=mysql.production.com  # or IP: 192.168.1.100
DB_PORT=3306
DB_USER=openpentest
DB_PASSWORD=your_secure_password
DB_NAME=openpentest
```

2. Initialize the external database:
```bash
# Create database
mysql -h mysql.production.com -u root -p
> CREATE DATABASE openpentest CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
> CREATE USER 'openpentest'@'%' IDENTIFIED BY 'your_secure_password';
> GRANT ALL PRIVILEGES ON openpentest.* TO 'openpentest'@'%';
> FLUSH PRIVILEGES;
> EXIT;

# Import schema and migrations
mysql -h mysql.production.com -u openpentest -p openpentest < ../backend/database_structure.sql
for f in ../backend/migrations/*.sql; do mysql -h mysql.production.com -u openpentest -p openpentest < "$f"; done
```

3. Start services (MySQL container will NOT start):
```bash
docker-compose up -d
```

## 🛠️ Pre-installed Security Tools

The backend container includes all OWASP security tools:

### Reconnaissance
- Nmap, Subfinder, Httpx, Katana, Naabu
- DNS utils, Whatweb, Wafw00f

### Vulnerability Scanning
- Nuclei, Nikto, Wapiti

### Directory Enumeration
- Gobuster, Dirb, Ffuf, Dirsearch

### Injection Testing
- SQLMap, Commix, Dalfox, Ghauri, Arjun

### Authentication Testing
- Hydra, Medusa

### Specialized Tools
- WPScan, Testssl.sh, SSLyze

## 🚀 Quick Start

### 1. Prerequisites

- Docker Engine 20.10+
- Docker Compose 2.0+
- 8GB RAM (minimum)
- 20GB free disk space

### 2. Configuration

#### Option A: Automatic Key Generation (Recommended)

Use the provided script to automatically generate secure keys:

```bash
cd docker
./generate-keys.sh --save
```

This will:
- Create `.env` from `.env.example`
- Generate all security keys automatically
- Save them to `.env` with secure permissions

#### Option B: Manual Configuration

```bash
cd docker
cp .env.example .env
./generate-keys.sh  # Shows generated keys (doesn't save)
```

Then manually copy the keys to `.env`, or generate them yourself:

```bash
# Generate keys manually
SECRET_KEY=$(openssl rand -hex 32)
NEXTAUTH_SECRET=$(openssl rand -hex 32)
ENCRYPTION_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
```

Edit `.env` and update:

```env
# Security Keys (generated above)
SECRET_KEY=your_generated_secret_key
NEXTAUTH_SECRET=your_generated_nextauth_secret
ENCRYPTION_KEY=your_generated_encryption_key

# Database passwords
MYSQL_ROOT_PASSWORD=your_secure_root_password
DB_PASSWORD=your_secure_db_password
```

📖 **For detailed key management guide, see [KEYS.md](KEYS.md)**

### 3. Build and Start

```bash
# Build all images (first time only, ~15-20 minutes)
docker-compose build

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

### 4. Verify Installation

```bash
# Check service status
docker-compose ps

# Health check
curl http://localhost:8000/health

# Expected response:
# {
#   "status": "healthy",
#   "database_connected": true,
#   "redis_connected": true,
#   "celery_workers": 1
# }
```

### 5. Access Application

| Service | URL | Credentials |
|---------|-----|-------------|
| **Frontend** | http://localhost:3000 | admin@openpentest.com / admin123 |
| **API Docs** | http://localhost:8000/docs | - |
| **Health** | http://localhost:8000/health | - |

⚠️ **Change default credentials immediately after first login!**

## 📋 Service Management

### Start/Stop Services

```bash
# Start all services
docker-compose up -d

# Stop all services
docker-compose down

# Restart a specific service
docker-compose restart backend

# View logs for a specific service
docker-compose logs -f celery
```

### Rebuild After Code Changes

```bash
# Rebuild and restart
docker-compose up -d --build

# Rebuild specific service
docker-compose build backend
docker-compose up -d backend
```

## 🗄️ Database Management

### Initial Setup

The database is automatically initialized on first run with:
1. Schema from `backend/database_structure.sql`
2. Migrations from `backend/migrations/`

### Create Admin User

If you need to manually create an admin:

```bash
docker-compose exec mysql mysql -u openpentest -p openpentest
```

```sql
INSERT INTO User (id, name, username, email, password, role, organization, isActive, canUseAI, maxScansPerDay, createdAt, updatedAt)
VALUES (
    UUID(),
    'Administrator',
    'admin',
    'admin@openpentest.com',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYIBwtK112u',
    'SUPER_ADMIN',
    'OpenPenTest',
    1, 1, 100, NOW(), NOW()
);
EXIT;
```

### Backup Database

```bash
# Backup
docker-compose exec mysql mysqldump -u openpentest -p openpentest > backup_$(date +%Y%m%d).sql

# Restore
docker-compose exec -T mysql mysql -u openpentest -p openpentest < backup_20240101.sql
```

## 🔧 Troubleshooting

### Scans Stuck in "QUEUED"

```bash
# Check Celery worker logs
docker-compose logs celery

# Restart Celery
docker-compose restart celery
```

### Database Connection Errors

```bash
# Check MySQL is running
docker-compose ps mysql

# View MySQL logs
docker-compose logs mysql

# Verify credentials in .env match docker-compose.yml
```

### "Out of Memory" Errors

```bash
# Increase Docker memory limit to 8GB minimum
# Docker Desktop → Settings → Resources → Memory

# Or reduce concurrent scans
# Edit .env: MAX_CONCURRENT_SCANS=1
```

### Permission Errors on Scan Results

```bash
# Fix permissions
docker-compose exec backend chmod -R 777 /app/storage/scans
docker-compose exec backend chmod -R 777 /app/logs
```

## 🌐 Production Deployment

### 1. Update Environment

Edit `.env` for production:

```env
# Production URLs
NEXTAUTH_URL=https://opt.yourdomain.com
NEXT_PUBLIC_API_URL=https://opt.yourdomain.com
NEXT_PUBLIC_FRONTEND_URL=https://opt.yourdomain.com
ALLOWED_ORIGINS=https://opt.yourdomain.com

# Secure passwords
MYSQL_ROOT_PASSWORD=<strong_random_password>
DB_PASSWORD=<strong_random_password>

# Generated security keys
SECRET_KEY=<generated_with_openssl>
NEXTAUTH_SECRET=<generated_with_openssl>
ENCRYPTION_KEY=<generated_with_fernet>
```

### 2. Add Nginx Reverse Proxy

See `nginx.conf` for production Nginx configuration with SSL.

### 3. Enable SSL

```bash
# Copy SSL certificates
sudo cp your_certificate.crt /etc/ssl/opt/fullchain.pem
sudo cp your_private.key /etc/ssl/opt/privkey.pem
sudo chmod 600 /etc/ssl/opt/privkey.pem
```

### 4. Production Start

```bash
# Build for production
docker-compose build --no-cache

# Start in production mode
docker-compose up -d

# Monitor logs
docker-compose logs -f
```

## 📊 Monitoring

### View Resource Usage

```bash
# Container stats
docker stats

# Disk usage
docker system df

# Volume usage
docker volume ls
```

### Clean Up

```bash
# Remove stopped containers
docker-compose down

# Remove volumes (CAUTION: deletes all data)
docker-compose down -v

# Clean Docker cache
docker system prune -a
```

## 🔐 Security Best Practices

1. **Change Default Credentials**: Update admin password immediately
2. **Secure Keys**: Generate unique keys for production
3. **Enable 2FA**: Configure two-factor authentication for admin accounts
4. **Use HTTPS**: Deploy with SSL certificates in production
5. **Firewall**: Restrict access to ports 3000, 8000, 3306, 6379
6. **Regular Updates**: Keep Docker images and tools updated
7. **Backup Database**: Schedule regular backups
8. **Monitor Logs**: Check logs regularly for suspicious activity

## 📝 Environment Variables Reference

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_USER` | MySQL username | openpentest |
| `DB_PASSWORD` | MySQL password | openpentest123 |
| `DB_NAME` | MySQL database name | openpentest |
| `SECRET_KEY` | Backend API secret | (generate) |
| `NEXTAUTH_SECRET` | NextAuth JWT secret | (generate) |
| `ENCRYPTION_KEY` | Fernet encryption key | (generate) |
| `OPENAI_API_KEY` | OpenAI API key (optional) | - |
| `ANTHROPIC_API_KEY` | Anthropic API key (optional) | - |
| `GEMINI_API_KEY` | Google Gemini API key (optional) | - |
| `MAX_CONCURRENT_SCANS` | Max concurrent scans | 3 |
| `USER_MAX_ACTIVE_SCANS` | Max active scans per user | 1 |

## 🆘 Support

For issues and questions:
- Check logs: `docker-compose logs -f`
- GitHub Issues: https://github.com/your-org/openpentest/issues
- Documentation: See `/installation.md`

## 📄 License

See LICENSE file in project root.
