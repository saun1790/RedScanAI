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

---

## 6. Install Security Tools

```bash
chmod +x scripts/install_tools.sh
./scripts/install_tools.sh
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
INSERT INTO User (id, name, email, password, role, organization, isActive, canUseAI, maxScansPerDay, createdAt)
VALUES (
    UUID(),
    'Administrator',
    'admin@openpentest.com',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYIBwtK112u',
    'SUPER_ADMIN',
    'OpenPenTest',
    1, 1, 100, NOW()
);
EXIT;
```

> **Default credentials:** `admin@openpentest.com` / `admin123`

---

## 9. Install Frontend

```bash
cd frontend
npm install
```

---

## 10. Start Services

```bash
./scripts/run_services.sh
```

Or manually:

```bash
# Terminal 1 - Backend
cd backend && source venv/bin/activate
uvicorn api_server:app --host 0.0.0.0 --port 8000

# Terminal 2 - Celery Worker
cd backend && source venv/bin/activate
celery -A celery_app worker --loglevel=info -B

# Terminal 3 - Frontend
cd frontend && npm run dev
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

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Scans stuck in "queued" | Celery worker not running. Check `ps aux \| grep celery` |
| Database connection error | Verify MySQL is running and `.env` credentials are correct |
| Redis connection error | Start Redis: `redis-server` or `brew services start redis` |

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
    server_name opt.system.local;
    return 301 https://$server_name$request_uri;
}

# HTTPS Server
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name opt.system.local;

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

### 16. Update Environment for Production

Edit `.env`:

```env
# Update URLs for production domain
NEXTAUTH_URL=https://opt.system.local
NEXT_PUBLIC_API_URL=https://opt.system.local
NEXT_PUBLIC_FRONTEND_URL=https://opt.system.local
ALLOWED_ORIGINS=https://opt.system.local
```

### 17. Systemd Services (Optional)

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
ExecStart=/opt/openpentest/backend/venv/bin/uvicorn api_server:app --host 127.0.0.1 --port 8000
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

Enable services:

```bash
sudo systemctl daemon-reload
sudo systemctl enable openpentest-backend openpentest-celery
sudo systemctl start openpentest-backend openpentest-celery
```

---

## Final Verification

Access: **https://opt.system.local**

```bash
# Check all services
curl -k https://opt.system.local/health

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

See [docker/docker-compose.yml](docker/docker-compose.yml) for containerized deployment.
