# OpenPenTest (OPT) - Quick Installation Guide

## Requirements

| Component | Version |
|-----------|---------|
| Python | 3.11+ |
| Node.js | 18.x+ |
| MySQL | 8.0+ |
| Redis | 6.0+ |
| RAM | 4GB min (8GB recommended) |

---

## 1. Clone Repository

```bash
git clone https://github.com/your-org/openpentest.git
cd openpentest
```

---

## 2. Install System Dependencies

### Ubuntu/Debian
```bash
sudo apt update
sudo apt install -y python3.11 python3.11-venv python3-pip mysql-server redis-server git curl
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs
```

### Rocky Linux/RHEL
```bash
sudo dnf install -y python3.11 python3.11-pip mysql-server redis git curl nodejs
sudo systemctl enable --now mysqld redis
```

### macOS
```bash
brew install python@3.11 node@18 mysql redis
brew services start mysql redis
```

---

## 3. Configure MySQL

```bash
sudo mysql -u root
```

```sql
CREATE DATABASE openpentest CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'openpentest'@'localhost' IDENTIFIED BY 'YourSecurePassword';
GRANT ALL PRIVILEGES ON openpentest.* TO 'openpentest'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

---

## 4. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your values:

```env
# Database
DB_HOST=localhost
DB_PORT=3306
DB_USER=openpentest
DB_PASSWORD=YourSecurePassword
DB_NAME=openpentest

# Security Keys (generate with: openssl rand -hex 32)
SECRET_KEY=your_secret_key_here
NEXTAUTH_SECRET=your_nextauth_secret_here

# URLs
NEXTAUTH_URL=http://localhost:3000
NEXT_PUBLIC_API_URL=http://localhost:8000

# Encryption (generate with: python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
ENCRYPTION_KEY=your_encryption_key_here
```

---

## 5. Install Backend

```bash
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

**Key Dependencies:**
- FastAPI 0.115.5 - Web framework
- PyJWT 2.8.0 - JWT authentication
- Celery 5.6.0 - Task queue
- SQLAlchemy 2.0.36 - ORM
- bcrypt 4.2.1 - Password hashing
- cryptography 44.0.0 - API key encryption

---

## 6. Install Security Tools

The automated script installs all required security tools:

```bash
chmod +x scripts/install_tools.sh
./scripts/install_tools.sh
```

### Installed Tools Summary

| Tool | Category | Purpose |
|------|----------|---------|
| **Nmap** | Reconnaissance | Port scanning, service detection |
| **Nikto** | Vulnerability Scanning | Web server vulnerability scanner |
| **SQLMap** | Injection Testing | SQL injection detection & exploitation |
| **Nuclei** | Vulnerability Scanning | Template-based CVE scanner |
| **Gobuster** | Directory Enumeration | Directory/file brute-forcing |
| **FFUF** | Directory Enumeration | Fast web fuzzer |
| **Subfinder** | Reconnaissance | Subdomain discovery |
| **Httpx** | Reconnaissance | HTTP probing & tech detection |
| **Katana** | Reconnaissance | Deep web crawler |
| **Naabu** | Reconnaissance | Fast port scanner |
| **Dalfox** | Injection Testing | Advanced XSS scanner |
| **Ghauri** | Injection Testing | Advanced SQL injection scanner |
| **Arjun** | Reconnaissance | HTTP parameter discovery |
| **Dirsearch** | Directory Enumeration | Smart directory scanner |
| **WhatWeb** | Reconnaissance | Web technology fingerprinting |
| **TestSSL** | SSL/TLS Testing | SSL/TLS configuration testing |

### Console Tools (Available in Web Interface)

The **Security Console** (accessible via `/dashboard/console`) allows executing whitelisted commands:

| Command | Purpose | Example |
|---------|---------|---------|
| `ping` | Test connectivity | `ping google.com -c 4` |
| `nslookup` | DNS lookup | `nslookup example.com` |
| `dig` | DNS query | `dig example.com +short` |
| `host` | DNS lookup | `host example.com` |
| `whois` | Domain info | `whois example.com` |
| `traceroute` | Route tracing | `traceroute example.com` |
| `curl` | HTTP requests | `curl -I https://example.com` |
| `httpx` | HTTP toolkit | `httpx -silent -title example.com` |
| `whatweb` | Web fingerprinting | `whatweb example.com` |
| `subfinder` | Subdomain discovery | `subfinder -d example.com -silent` |
| `testssl` | SSL/TLS testing | `testssl --fast example.com` |

### Manual Installation (if script fails)

**Go-based tools (dalfox, katana, naabu):**
```bash
go install github.com/hahwul/dalfox/v2@latest
go install github.com/projectdiscovery/katana/cmd/katana@latest
go install github.com/projectdiscovery/naabu/v2/cmd/naabu@latest
```

**Python-based tools (arjun, ghauri, dirsearch):**
```bash
pip3 install arjun ghauri dirsearch
```

---

## 7. Setup Database

```bash
cd backend

# Import main structure
mysql -u openpentest -p openpentest < database_structure.sql

# Apply all migrations (in order)
mysql -u openpentest -p openpentest < migrations/001_add_api_keys_to_user.sql
mysql -u openpentest -p openpentest < migrations/002_add_is_archived_to_scan.sql
mysql -u openpentest -p openpentest < migrations/002_add_ai_tokens_cost.sql
mysql -u openpentest -p openpentest < migrations/003_create_ai_models_table.sql
mysql -u openpentest -p openpentest < migrations/007_add_user_own_api_keys.sql

# Verify tables
mysql -u openpentest -p openpentest -e "SHOW TABLES;"
```

> **Note:** If you get "Duplicate column" errors on migrations, it means the columns already exist in your dump - that's OK.

---

## 8. Create Admin User

```bash
mysql -u openpentest -p openpentest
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

> **Default credentials:** 
> - Email: `admin@openpentest.com` / Password: `admin123`
> - Username: `admin` / Password: `admin123`
>
> ⚠️ **Security**: Change this password immediately after first login.
> 
> **Enable 2FA** (recommended):
> 1. Login to http://localhost:3000
> 2. Go to Profile → Two-Factor Authentication
> 3. Scan QR code with Google Authenticator or Microsoft Authenticator
> 4. Enter 6-digit code to enable
> 5. Future logins will require the 2FA code

---

## 9. Install Frontend

```bash
cd frontend
npm install
```

**Key Dependencies:**
- Next.js 14.2.35 - React framework
- NextAuth.js 4.24.7 - Authentication
- jsonwebtoken 9.0.3 - JWT signing
- Prisma 5.22.0 - Database ORM
- shadcn/ui - UI components

---

## 10. Start Services

### Development Mode

```bash
./scripts/run_services.sh
```

Or manually:

```bash
# Terminal 1 - Backend
cd backend && source venv/bin/activate
uvicorn api_server:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 - Celery Worker
cd backend && source venv/bin/activate
celery -A celery_app worker --loglevel=info -B

# Terminal 3 - Frontend (Development)
cd frontend && npm run dev
```

### Production Mode

```bash
# Backend (with 4 workers for production)
cd backend && source venv/bin/activate
uvicorn api_server:app --host 0.0.0.0 --port 8000 --workers 4

# Frontend (build and start)
cd frontend
npm run build
npm run start
```

---

## 11. Verify Installation

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| API Docs | http://localhost:8000/docs |
| Health Check | http://localhost:8000/health |

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "database_connected": true,
  "redis_connected": true,
  "celery_workers": 1
}
```

---

## Quick Commands

| Action | Command |
|--------|---------|
| Start all | `./scripts/run_services.sh` |
| Stop all | `./scripts/stop_services.sh` |
| Restart all | `./scripts/restart_services.sh` |
| Check status | `curl http://localhost:8000/health` |

---

## Security Configuration

### JWT Authentication

The application uses JWT tokens for secure communication between frontend and backend:

1. **NextAuth JWT** - User authentication with session tokens
2. **Backend Validation** - FastAPI dependencies verify JWT signatures
3. **Shared Secret** - `NEXTAUTH_SECRET` signs and validates all tokens

**Generate secure keys:**

```bash
# NEXTAUTH_SECRET (used for JWT signing)
openssl rand -hex 32

# SECRET_KEY (backend API secret)
openssl rand -hex 32

# ENCRYPTION_KEY (Fernet key for AI API keys)
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

**Important:** Never share these keys or commit them to git.

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Scans stuck in "queued" | Celery worker not running. Check `ps aux \| grep celery` |
| Database connection error | Verify MySQL is running and `.env` credentials are correct |
| Redis connection error | Start Redis: `redis-server` or `brew services start redis` |
| JWT authentication errors | Ensure `NEXTAUTH_SECRET` is identical in frontend and backend `.env` |
| 401 Unauthorized on API calls | Check JWT token generation in browser DevTools → Network → Headers |
| Build errors with TypeScript | Run `cd frontend && npm install` to update dependencies |

---

## Production Deployment with Nginx + SSL

### 12. Install Nginx

```bash
# Ubuntu/Debian
sudo apt install -y nginx

# Rocky Linux/RHEL
sudo dnf install -y nginx
```

### 13. SSL Certificate Setup

Place your SSL certificates in `/etc/ssl/`:

```bash
sudo mkdir -p /etc/ssl/opt

# Copy your certificates
sudo cp your_certificate.crt /etc/ssl/opt/fullchain.pem
sudo cp your_private.key /etc/ssl/opt/privkey.pem

# Set permissions
sudo chmod 600 /etc/ssl/opt/privkey.pem
sudo chmod 644 /etc/ssl/opt/fullchain.pem
```

### 14. Configure Nginx

Create `/etc/nginx/sites-available/openpentest`:

```nginx
# Redirect HTTP to HTTPS
server {
    listen 80;
    listen [::]:80;
    server_name opt.cajamag.com.co;
    return 301 https://$server_name$request_uri;
}

# HTTPS Server
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name opt.cajamag.com.co;

    # SSL Certificates
    ssl_certificate /etc/ssl/opt/fullchain.pem;
    ssl_certificate_key /etc/ssl/opt/privkey.pem;

    # SSL Configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 1d;

    # Security Headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # Frontend (Next.js)
    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }

    # Backend API
    location /api/ {
        rewrite ^/api/(.*) /$1 break;
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
        proxy_connect_timeout 75s;
    }

    # Direct backend endpoints (health, docs, scans, etc.)
    location ~ ^/(health|docs|openapi.json|scans|endpoints|tools|ai|users|reports) {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
    }

    # WebSocket support for real-time updates
    location /ws {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_read_timeout 86400;
    }
}
```

### 15. Enable Site and Restart Nginx

```bash
# Enable site
sudo ln -sf /etc/nginx/sites-available/openpentest /etc/nginx/sites-enabled/

# Remove default site (optional)
sudo rm -f /etc/nginx/sites-enabled/default

# Test configuration
sudo nginx -t

# Restart Nginx
sudo systemctl restart nginx
sudo systemctl enable nginx
```

### 16. Set File Permissions

Set correct ownership and permissions for production:

```bash
# Assume installation at /opt/openpentest
cd /opt/openpentest

# Set ownership (www-data for Ubuntu/Debian, nginx for RHEL/Rocky)
sudo chown -R www-data:www-data .

# Application code: read/execute for all (755 for dirs, 644 for files)
sudo find . -type d -exec chmod 755 {} \;
sudo find . -type f -exec chmod 644 {} \;

# Scripts: make executable
sudo chmod +x scripts/*.sh

# Environment files: sensitive data (600 = owner read/write only)
sudo chmod 600 .env
sudo chmod 600 frontend/.env.local

# Directories that need write access:
sudo chmod 775 logs/
sudo chmod 775 backend/logs/
sudo chmod 775 backend/scans/
sudo chmod 775 scans/

# Python virtual environment: keep executable permissions
sudo chmod +x backend/venv/bin/*

# Node modules: executables
sudo chmod +x frontend/node_modules/.bin/*
```

**User by OS:**
- Ubuntu/Debian: `www-data`
- RHEL/Rocky/AlmaLinux: `nginx`
- Check with: `ps aux | grep nginx | grep -v grep`

### 17. Update Environment for Production

Edit `.env` (root) and `frontend/.env.local`:

```env
# Update URLs for production domain
NEXTAUTH_URL=https://opt.cajamag.com.co
NEXT_PUBLIC_API_URL=https://opt.cajamag.com.co
NEXT_PUBLIC_FRONTEND_URL=https://opt.cajamag.com.co
ALLOWED_ORIGINS=https://opt.cajamag.com.co
```

**IMPORTANT:** After changing environment variables, rebuild the frontend:

```bash
cd frontend
npm run build
```

> **Why?** Next.js embeds `NEXT_PUBLIC_*` variables into the code during build time. The app will NOT see new values until you rebuild.

### 18. Systemd Services (Optional)

Create `/etc/systemd/system/openpentest-backend.service`:

```ini
[Unit]
Description=OpenPenTest Backend API
After=network.target mysql.service redis.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/openpentest/backend
Environment=PATH=/opt/openpentest/backend/venv/bin
ExecStart=/opt/openpentest/backend/venv/bin/uvicorn api_server:app --host 127.0.0.1 --port 8000 --workers 4
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Create `/etc/systemd/system/openpentest-celery.service`:

```ini
[Unit]
Description=OpenPenTest Celery Worker
After=network.target redis.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/openpentest/backend
Environment=PATH=/opt/openpentest/backend/venv/bin
ExecStart=/opt/openpentest/backend/venv/bin/celery -A celery_app worker --loglevel=info -B
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Create `/etc/systemd/system/openpentest-frontend.service`:

```ini
[Unit]
Description=OpenPenTest Frontend (Next.js)
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/openpentest/frontend
Environment=PATH=/usr/bin:/usr/local/bin
Environment=NODE_ENV=production
ExecStart=/usr/bin/npm run start
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

**Note:** If using RHEL/Rocky Linux, change `User=www-data` to `User=nginx` in all service files.

Enable and start services:

```bash
sudo systemctl daemon-reload
sudo systemctl enable openpentest-backend openpentest-celery openpentest-frontend
sudo systemctl start openpentest-backend openpentest-celery openpentest-frontend
```

### 19. Service Management Commands

Once services are installed, you can manage them with these commands:

#### Ubuntu/Debian
```bash
# Start all services
sudo service openpentest-backend start
sudo service openpentest-celery start
sudo service openpentest-frontend start

# Stop all services
sudo service openpentest-backend stop
sudo service openpentest-celery stop
sudo service openpentest-frontend stop

# Restart all services
sudo service openpentest-backend restart
sudo service openpentest-celery restart
sudo service openpentest-frontend restart

# Check status
sudo service openpentest-backend status
sudo service openpentest-celery status
sudo service openpentest-frontend status
```

#### Rocky Linux/RHEL
```bash
# Start all services
sudo systemctl start openpentest-backend
sudo systemctl start openpentest-celery
sudo systemctl start openpentest-frontend

# Stop all services
sudo systemctl stop openpentest-backend
sudo systemctl stop openpentest-celery
sudo systemctl stop openpentest-frontend

# Restart all services
sudo systemctl restart openpentest-backend
sudo systemctl restart openpentest-celery
sudo systemctl restart openpentest-frontend

# Check status
sudo systemctl status openpentest-backend
sudo systemctl status openpentest-celery
sudo systemctl status openpentest-frontend

# View logs
sudo journalctl -u openpentest-backend -f
sudo journalctl -u openpentest-celery -f
sudo journalctl -u openpentest-frontend -f
```

#### Quick Restart All (after code updates)
```bash
# Ubuntu/Debian
sudo service openpentest-backend restart && sudo service openpentest-celery restart && sudo service openpentest-frontend restart

# Rocky Linux/RHEL
sudo systemctl restart openpentest-backend openpentest-celery openpentest-frontend
```

---

## Final Verification

Access: **https://opt.cajamag.com.co**

```bash
# Check all services
curl -k https://opt.cajamag.com.co/health

# Expected response
{
  "status": "healthy",
  "database_connected": true,
  "redis_connected": true,
  "celery_workers": 1
}
```

---

## Docker Deployment (Alternative)

Complete Docker setup with all dependencies, tools, and services pre-configured.

### Requirements

- Docker Engine 20.10+
- Docker Compose 2.0+
- 8GB RAM minimum
- 20GB disk space

### Quick Start (Local MySQL)

```bash
cd docker
./start.sh
```

**What it does:**
1. Generates secure keys automatically
2. Creates `.env` from template
3. Builds all Docker images (~15-20 min first time)
4. Starts all services (MySQL, Redis, Backend, Celery, Frontend)

**Access:**
- Frontend: http://localhost:3000
- API Docs: http://localhost:8000/docs
- Credentials: `admin@openpentest.com` / `admin123`

---

### Manual Setup

#### 1. Generate Security Keys

```bash
cd docker
./generate-keys.sh --save
```

Or generate manually:

```bash
openssl rand -hex 32  # SECRET_KEY
openssl rand -hex 32  # NEXTAUTH_SECRET
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"  # ENCRYPTION_KEY
```

#### 2. Configure Environment

Edit `docker/.env`:

```env
# Database (local container)
DB_HOST=mysql
DB_USER=openpentest
DB_PASSWORD=your_secure_password
DB_NAME=openpentest

# Security keys (generated above)
SECRET_KEY=your_generated_secret_key
NEXTAUTH_SECRET=your_generated_nextauth_secret
ENCRYPTION_KEY=your_generated_encryption_key

# Passwords
MYSQL_ROOT_PASSWORD=your_root_password
```

#### 3. Build and Start

```bash
# Build images
docker-compose build

# Start with local MySQL
docker-compose --profile local-db up -d

# Check status
docker-compose ps
```

#### 4. Verify Health

```bash
curl http://localhost:8000/health
```

Expected:
```json
{
  "status": "healthy",
  "database_connected": true,
  "redis_connected": true,
  "celery_workers": 1
}
```

---

### External Database Setup

Use an existing MySQL server instead of Docker container.

#### 1. Configure Database

```sql
-- On your external MySQL server
CREATE DATABASE openpentest CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'openpentest'@'%' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON openpentest.* TO 'openpentest'@'%';
FLUSH PRIVILEGES;
```

#### 2. Import Schema

```bash
# From your external server or workstation
mysql -h your-mysql-server.com -u openpentest -p openpentest < backend/database_structure.sql

# Apply migrations
for f in backend/migrations/*.sql; do
  mysql -h your-mysql-server.com -u openpentest -p openpentest < "$f"
done
```

#### 3. Update Environment

Edit `docker/.env`:

```env
# Point to external database
DB_HOST=your-mysql-server.com  # or IP: 192.168.1.100
DB_PORT=3306
DB_USER=openpentest
DB_PASSWORD=your_password
DB_NAME=openpentest
```

#### 4. Start Without Local MySQL

```bash
# MySQL container will NOT start
docker-compose up -d
```

---

### Service Management

```bash
# Start all services
docker-compose up -d

# Stop all services
docker-compose down

# View logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f backend
docker-compose logs -f celery

# Restart specific service
docker-compose restart backend

# Rebuild after code changes
docker-compose up -d --build
```

---

### Makefile Commands

```bash
make setup          # Complete first-time setup
make up             # Start all services
make down           # Stop all services
make logs           # View all logs
make health         # Check service health
make backend        # View backend logs
make celery         # View Celery logs
make db-backup      # Backup MySQL database
make db-shell       # Open MySQL shell
```

---

### Production Deployment

#### 1. Update Environment

Edit `docker/.env`:

```env
# Production URLs
NEXTAUTH_URL=https://opt.yourdomain.com
NEXT_PUBLIC_API_URL=https://opt.yourdomain.com
NEXT_PUBLIC_FRONTEND_URL=https://opt.yourdomain.com
ALLOWED_ORIGINS=https://opt.yourdomain.com

# Strong passwords
MYSQL_ROOT_PASSWORD=<strong_random_password>
DB_PASSWORD=<strong_random_password>

# Regenerate keys for production
SECRET_KEY=$(openssl rand -hex 32)
NEXTAUTH_SECRET=$(openssl rand -hex 32)
ENCRYPTION_KEY=<generate_with_fernet>
```

#### 2. Build for Production

```bash
docker-compose build --no-cache
docker-compose up -d
```

#### 3. Add Nginx Reverse Proxy

Create `/etc/nginx/sites-available/openpentest`:

```nginx
server {
    listen 443 ssl http2;
    server_name opt.yourdomain.com;

    ssl_certificate /etc/ssl/opt/fullchain.pem;
    ssl_certificate_key /etc/ssl/opt/privkey.pem;

    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # Backend API
    location ~ ^/(health|docs|scans|endpoints|tools|ai|users|reports) {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_read_timeout 300s;
    }
}
```

Enable and restart:

```bash
sudo ln -s /etc/nginx/sites-available/openpentest /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

### Troubleshooting

| Issue | Solution |
|-------|----------|
| **Scans stuck in "QUEUED"** | `docker-compose restart celery` |
| **Database connection error** | Check MySQL is running: `docker-compose ps mysql` |
| **Port already in use** | Change ports in `.env`: `BACKEND_PORT=8001` |
| **Out of memory** | Increase Docker memory limit to 8GB minimum |
| **Permission errors** | `docker-compose exec backend chmod -R 777 /app/storage/scans` |

---

### What's Included

**Services:**
- MySQL 8.0 (optional, can use external DB)
- Redis 7 (cache & Celery broker)
- Backend (FastAPI + all security tools)
- Celery Worker (background scans)
- Frontend (Next.js)

**Pre-installed Tools:**
- Reconnaissance: Nmap, Subfinder, Httpx, Katana, Naabu
- Vulnerability Scanning: Nuclei, Nikto, Wapiti
- Directory Enumeration: Gobuster, Dirb, Ffuf, Dirsearch
- Injection Testing: SQLMap, Commix, Dalfox, Ghauri, Arjun
- Authentication: Hydra, Medusa
- Specialized: WPScan, Testssl.sh, SSLyze

**Documentation:**
- Complete guide: [docker/README.md](docker/README.md)
- Key management: [docker/KEYS.md](docker/KEYS.md)
- Database options: Local vs External MySQL
