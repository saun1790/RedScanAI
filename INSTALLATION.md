# Installation Guide - OPT (OpenPenTest)

Guía completa de instalación de **OpenPenTest v4.0** para Ubuntu 20.04+/22.04+ y Rocky Linux 9.6.

---

## 📋 Requisitos del Sistema

### Software Requerido
- **OS**: Ubuntu 20.04+/22.04+ o Rocky Linux 9.6
- **Python**: 3.11 o superior
- **Node.js**: 18.x o superior
- **MySQL**: 8.0 o superior
- **Redis**: 6.0 o superior
- **Git**: Para clonar el repositorio
- **Memoria RAM**: Mínimo 4GB (recomendado 8GB+)
- **Disco**: Mínimo 20GB de espacio libre

---

## 🐧 Instalación en Ubuntu 20.04/22.04

### 1. Actualizar el Sistema

```bash
sudo apt update && sudo apt upgrade -y
```

### 2. Instalar Dependencias del Sistema

```bash
# Python 3.11+
sudo apt install -y python3.11 python3.11-venv python3.11-dev python3-pip

# Node.js 18.x
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs

# MySQL Server 8.0
sudo apt install -y mysql-server mysql-client

# Redis Server
sudo apt install -y redis-server

# Herramientas de desarrollo
sudo apt install -y build-essential libssl-dev libffi-dev git curl wget
```

### 3. Configurar MySQL

```bash
# Iniciar MySQL
sudo systemctl start mysql
sudo systemctl enable mysql

# Configurar seguridad (opcional pero recomendado)
sudo mysql_secure_installation

# Crear base de datos y usuario
sudo mysql -u root -p
```

**En el prompt de MySQL:**

```sql
CREATE DATABASE openpentest CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'openpentest'@'localhost' IDENTIFIED BY 'S1st3m4s018*+';
GRANT ALL PRIVILEGES ON openpentest.* TO 'openpentest'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### 4. Configurar Redis

```bash
sudo systemctl start redis-server
sudo systemctl enable redis-server

# Verificar que Redis está corriendo
redis-cli ping
# Debe responder: PONG
```

### 5. Clonar el Proyecto

```bash
cd /opt
sudo git clone https://github.com/tu-usuario/vulnerabilidades.git openpentest
sudo chown -R $USER:$USER /opt/openpentest
cd /opt/openpentest
```

### 6. Configurar Variables de Entorno

**Un solo archivo `.env` en la raíz del proyecto (usado por backend y frontend):**

```bash
cd /opt/openpentest
cp .env.example .env
nano .env
```

**Configurar `/opt/openpentest/.env`:**

```env
# Database Configuration - MySQL 8 (variables individuales, más fácil de manejar)
DB_HOST=localhost
DB_PORT=3306
DB_USER=openpentest
DB_PASSWORD=S1st3m4s018*+
DB_NAME=openpentest

# API Security (Generate with: openssl rand -hex 32)
SECRET_KEY=your_generated_secret_here
NEXTAUTH_SECRET=your_generated_nextauth_secret_here

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# URLs
NEXTAUTH_URL=http://localhost:3000
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_FRONTEND_URL=http://localhost:3000
ALLOWED_ORIGINS=http://localhost:3000,http://localhost

# Scan Configuration
SCAN_RESULTS_DIR=./backend/scans
MAX_CONCURRENT_SCANS=3
SCAN_TIMEOUT=3600

# Encryption Key (REQUIRED - Generate with command below)
ENCRYPTION_KEY=your_generated_encryption_key_here
```

> **Nota:** El sistema construye automáticamente `DATABASE_URL` desde las variables individuales. 
> Esto facilita el cambio de host de base de datos para instalaciones remotas.
> Para base de datos remota, solo cambia `DB_HOST=192.168.1.100`
**Generar claves de seguridad:**

```bash
# SECRET_KEY y NEXTAUTH_SECRET
openssl rand -hex 32
openssl rand -hex 32

# ENCRYPTION_KEY
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Reemplazar los valores en el archivo `.env` con las claves generadas.

### 7. Instalar Dependencias Python (Backend)

```bash
cd /opt/openpentest/backend

# Crear entorno virtual
python3.11 -m venv venv

# Activar entorno virtual
source venv/bin/activate

# Instalar dependencias
pip install --upgrade pip
pip install -r requirements.txt

# Verificar instalación
python -c "import sqlalchemy, fastapi, celery; print('✅ Dependencias instaladas correctamente')"
```

### 8. Instalar Herramientas de Seguridad

```bash
cd /opt/openpentest
chmod +x scripts/install_tools.sh
sudo ./scripts/install_tools.sh
```

Este script instala:
- nmap, nikto, nuclei, ZAP
- sqlmap, wpscan, dirb, gobuster
- testssl, sslyze, whatweb, wafw00f
- subfinder, httpx, ffuf

### 9. Crear Estructura de la Base de Datos

```bash
cd /opt/openpentest/backend

# Importar estructura completa
mysql -u openpentest -p openpentest < database_structure.sql

# Aplicar migración de API keys
mysql -u openpentest -p openpentest < migrations/001_add_api_keys_to_user.sql

# Verificar tablas
mysql -u openpentest -p openpentest -e "SHOW TABLES;"
```

### 10. Crear Usuario Administrador

```bash
# Conectar a MySQL
mysql -u openpentest -p openpentest
```

**Ejecutar en MySQL** (reemplazar `$2b$12$HASH...` con hash generado):

```sql
-- Primero generar hash bcrypt de la contraseña "admin123"
-- Ejecutar en terminal Python:
-- python3 -c "import bcrypt; print(bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8'))"

INSERT INTO User (id, name, email, password, role, organization, isActive, canUseAI, maxScansPerDay, createdAt)
VALUES (
    UUID(),
    'Administrator',
    'admin@openpentest.com',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYIBwtK112u',  -- Hash de "admin123"
    'SUPER_ADMIN',
    'OpenPenTest',
    1,
    1,
    100,
    NOW()
);

-- Verificar
SELECT id, name, email, role FROM User WHERE email = 'admin@openpentest.com';
EXIT;
```

**Credenciales por defecto:**
- **Email**: `admin@openpentest.com`
- **Password**: `admin123`
- **Role**: SUPER_ADMIN

⚠️ **IMPORTANTE**: Cambia la contraseña después del primer login en Settings.

**Nota sobre el hash**: El hash `$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYIBwtK112u` corresponde a la contraseña `admin123`. Si quieres usar otra contraseña, genera tu propio hash con:

```bash
python3 -c "import bcrypt; print(bcrypt.hashpw('tu_password'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8'))"
```

### 11. Instalar Dependencias Node.js (Frontend)

```bash
cd /opt/openpentest/frontend
npm install

# Verificar instalación
npm list next react
```

### 12. Iniciar los Servicios

```bash
cd /opt/openpentest
chmod +x scripts/run_services.sh scripts/stop_services.sh
./scripts/run_services.sh
```

Este script inicia automáticamente:
- ✅ **Backend FastAPI** (Puerto 8000) - API REST
- ✅ **Celery Worker** - Procesamiento de scans en background
- ✅ **Celery Beat** - Tareas programadas (limpieza, monitoreo)
- ✅ **Flower** - Monitoreo de Celery (Puerto 5555)
- ✅ **Frontend Next.js** (Puerto 3000) - Interfaz web

> **Importante**: El Celery Worker es esencial para que los scans se ejecuten. 
> Sin él, los scans quedarán en estado "queued" permanentemente.

**Para detener los servicios:**

```bash
./scripts/stop_services.sh
```

### 13. Verificar la Instalación

Abrir en el navegador:

- **Frontend**: http://localhost:3000 o http://your-server-ip:3000
- **Backend API**: http://localhost:8000/docs
- **Flower (Celery UI)**: http://localhost:5555

**Verificar servicios corriendo:**

```bash
# Ver procesos activos
ps aux | grep -E "uvicorn|celery|next"

# Verificar salud del sistema
curl http://localhost:8000/health | python3 -m json.tool

# Debe mostrar:
# {
#   "status": "healthy",
#   "celery_workers": 1,    ← Debe ser mayor a 0
#   "redis_connected": true,
#   "total_scans": 0
# }
```

**Login con:**
- Email: `admin@openpentest.com`
- Password: `admin123`

---

## 🔴 Instalación en Rocky Linux 9.6

### 1. Actualizar el Sistema

```bash
sudo dnf update -y
sudo dnf install -y epel-release
```

### 2. Instalar Dependencias del Sistema

```bash
# Python 3.11+
sudo dnf install -y python3.11 python3.11-devel python3.11-pip

# Node.js 18.x
sudo dnf module enable nodejs:18
sudo dnf install -y nodejs npm

# MySQL Server 8.0
sudo dnf install -y mysql-server mysql

# Redis Server
sudo dnf install -y redis

# Herramientas de desarrollo
sudo dnf install -y gcc gcc-c++ make openssl-devel libffi-devel git wget curl
```

### 3. Configurar MySQL

```bash
# Iniciar MySQL
sudo systemctl start mysqld
sudo systemctl enable mysqld

# Obtener contraseña temporal (solo primera vez)
sudo grep 'temporary password' /var/log/mysqld.log

# Configurar seguridad
sudo mysql_secure_installation

# Crear base de datos y usuario
mysql -u root -p
```

**En el prompt de MySQL:**

```sql
CREATE DATABASE openpentest CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'openpentest'@'localhost' IDENTIFIED BY 'S1st3m4s018*+';
GRANT ALL PRIVILEGES ON openpentest.* TO 'openpentest'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### 4. Configurar Redis

```bash
sudo systemctl start redis
sudo systemctl enable redis

# Verificar
redis-cli ping
# Debe responder: PONG
```

### 5. Configurar Firewall (si aplica)

```bash
# Abrir puertos necesarios
sudo firewall-cmd --permanent --add-port=3000/tcp  # Frontend
sudo firewall-cmd --permanent --add-port=8000/tcp  # Backend API
sudo firewall-cmd --permanent --add-port=5555/tcp  # Flower
sudo firewall-cmd --reload
```

### 6-14. Seguir los Mismos Pasos que Ubuntu

Los pasos 5-14 de Ubuntu son idénticos para Rocky Linux:
- Clonar proyecto
- Configurar .env files
- Instalar dependencias Python
- Instalar herramientas de seguridad
- Crear base de datos
- Crear usuario admin
- Instalar dependencias Node.js
- Iniciar servicios
- Verificar instalación

---

## 🔧 Configuración Adicional

### Configurar como Servicio Systemd (Producción)

**Backend Service:**

```bash
sudo nano /etc/systemd/system/openpentest-backend.service
```

```ini
[Unit]
Description=OpenPenTest Backend API
After=network.target mysql.service redis.service

[Service]
Type=simple
User=your_user
WorkingDirectory=/opt/openpentest/backend
Environment="PATH=/opt/openpentest/backend/venv/bin"
ExecStart=/opt/openpentest/backend/venv/bin/python -m uvicorn api_server:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

**Celery Worker Service:**

```bash
sudo nano /etc/systemd/system/openpentest-celery.service
```

```ini
[Unit]
Description=OpenPenTest Celery Worker
After=network.target redis.service

[Service]
Type=simple
User=your_user
WorkingDirectory=/opt/openpentest/backend
Environment="PATH=/opt/openpentest/backend/venv/bin"
ExecStart=/opt/openpentest/backend/venv/bin/celery -A celery_app worker --loglevel=info
Restart=always

[Install]
WantedBy=multi-user.target
```

**Frontend Service:**

```bash
sudo nano /etc/systemd/system/openpentest-frontend.service
```

```ini
[Unit]
Description=OpenPenTest Frontend
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/opt/openpentest/frontend
Environment="PATH=/usr/bin:/usr/local/bin"
ExecStart=/usr/bin/npm run dev
Restart=always

[Install]
WantedBy=multi-user.target
```

**Habilitar servicios:**

```bash
sudo systemctl daemon-reload
sudo systemctl enable openpentest-backend
sudo systemctl enable openpentest-celery
sudo systemctl enable openpentest-frontend

sudo systemctl start openpentest-backend
sudo systemctl start openpentest-celery
sudo systemctl start openpentest-frontend
```

### Configurar Nginx como Proxy Reverso (Opcional)

```bash
sudo apt install -y nginx  # Ubuntu
sudo dnf install -y nginx  # Rocky Linux

sudo nano /etc/nginx/sites-available/openpentest
```

```nginx
server {
    listen 80;
    server_name your_domain.com;

    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    # Backend API
    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/openpentest /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

## 🔐 Configuración de API Keys (Post-Instalación)

Las API keys para IA (OpenAI, Anthropic, Google) se configuran **después de la instalación** desde la interfaz web:

1. Login en http://localhost:3000
2. Ir a **Settings** (engranaje arriba derecha)
3. Sección **AI API Keys**
4. Agregar tus keys (se almacenan encriptadas)
5. Guardar cambios

**No es necesario configurar API keys en archivos .env** - cada usuario gestiona sus propias keys desde la UI.

---

## 🚀 Comandos Útiles

### Detener Servicios

```bash
cd /opt/openpentest
./scripts/stop_services.sh
```

### Ver Logs

```bash
# Backend
tail -f /opt/openpentest/backend/logs/uvicorn.log

# Celery
tail -f /opt/openpentest/backend/celery.log

# Frontend
cd /opt/openpentest/frontend
npm run dev  # Ver logs en terminal
```

### Reiniciar MySQL

```bash
sudo systemctl restart mysql      # Ubuntu
sudo systemctl restart mysqld     # Rocky Linux
```

### Reiniciar Redis

```bash
sudo systemctl restart redis-server  # Ubuntu
sudo systemctl restart redis         # Rocky Linux
```

### Verificar Estado de Servicios

```bash
# Verificar puertos
sudo netstat -tulpn | grep -E '3000|8000|5555|3306|6379'

# Verificar procesos
ps aux | grep -E 'uvicorn|celery|node'
```

---

## 🐛 Troubleshooting

### Scan Queda en Estado "Queued" Permanentemente

**Causa**: El Celery Worker no está corriendo.

```bash
# Verificar si Celery Worker está activo
ps aux | grep "celery.*worker"

# Verificar salud del sistema
curl http://localhost:8000/health | python3 -m json.tool
# Debe mostrar: "celery_workers": 1 o más

# Si no está corriendo, iniciar servicios
cd /opt/openpentest
./scripts/run_services.sh

# O iniciar solo el worker manualmente
cd /opt/openpentest/backend
source venv/bin/activate
celery -A celery_app worker --loglevel=info
```

### Error: "Can't connect to MySQL server"

```bash
# Verificar que MySQL está corriendo
sudo systemctl status mysql    # Ubuntu
sudo systemctl status mysqld   # Rocky Linux

# Verificar conexión
mysql -u openpentest -p -h localhost openpentest

# Verificar variables en .env
cat /opt/openpentest/.env | grep DB_
# Debe mostrar: DB_HOST=localhost, DB_PORT=3306, etc.
```

### Error: "Redis connection refused"

```bash
# Verificar Redis
sudo systemctl status redis-server  # Ubuntu
sudo systemctl status redis         # Rocky Linux

redis-cli ping
# Debe responder: PONG
```

### Error: "Port 8000 already in use"

```bash
# Encontrar proceso usando el puerto
sudo lsof -i:8000

# Matar proceso
sudo kill -9 <PID>

# O usar el script
./scripts/stop_services.sh
```

### Error: "Module not found" (Python)

```bash
cd /opt/openpentest/backend
source venv/bin/activate
pip install -r requirements.txt
```

### Error: Frontend no compila

```bash
cd /opt/openpentest/frontend
rm -rf node_modules package-lock.json
npm install
npm run build
```

### Error: "Prisma Client not generated"

```bash
cd /opt/openpentest/frontend
npm run db:generate
```

### Regenerar Base de Datos

```bash
mysql -u openpentest -p
DROP DATABASE openpentest;
CREATE DATABASE openpentest CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;

cd /opt/openpentest/backend
mysql -u openpentest -p openpentest < database_structure.sql
mysql -u openpentest -p openpentest < migrations/001_add_api_keys_to_user.sql
python create_admin.py
```

---

## 📊 Verificación Post-Instalación

### Checklist Completo

- [ ] MySQL corriendo en puerto 3306
- [ ] Redis corriendo en puerto 6379
- [ ] **Celery Worker activo** (verifica con `/health` endpoint)
- [ ] Backend API respondiendo en http://localhost:8000/docs
- [ ] Frontend cargando en http://localhost:3000
- [ ] Flower UI accesible en http://localhost:5555
- [ ] Login con admin@openpentest.com funciona
- [ ] Crear scan de prueba exitoso (no queda en "queued")
- [ ] Herramientas de seguridad instaladas (`nuclei -version`, `nmap --version`)

### Test de Conectividad

```bash
# Test Backend
curl http://localhost:8000/health | python3 -m json.tool

# Verificar Celery Worker (CRÍTICO)
# Debe mostrar "celery_workers": 1 o más
# Si es 0, los scans quedarán en "queued" permanentemente
curl http://localhost:8000/health

# Test Redis
redis-cli ping

# Test MySQL
mysql -u openpentest -p openpentest -e "SELECT COUNT(*) FROM User;"
```

---

## 📝 Notas Importantes

1. **Cambiar contraseña admin**: Después del primer login, cambiar la contraseña en Settings
2. **Seguridad**: Regenerar SECRET_KEY, NEXTAUTH_SECRET y ENCRYPTION_KEY para producción
3. **Firewall**: Abrir solo puertos necesarios en producción
4. **Backups**: Configurar backups automáticos de la base de datos MySQL
5. **Logs**: Monitorear logs regularmente en `/opt/openpentest/backend/logs/`
6. **Actualizaciones**: Hacer `git pull` periódicamente para obtener actualizaciones

---

## 🆘 Soporte

- **Logs**: `/opt/openpentest/backend/logs/`
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

---

**Versión**: v4.0  
**Última actualización**: Diciembre 2025  
**Sistema Operativo**: Ubuntu 20.04+/22.04+ | Rocky Linux 9.6
