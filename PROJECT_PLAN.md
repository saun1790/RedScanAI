# OPT - OpenPenTest v4.0 - Project Plan

**Última actualización**: 29 Diciembre 2024
**Estado**: v4.0 OPERACIONAL ✅

---

## 📋 Estado Actual

### ✅ Completado

#### Sistema Base
- [x] Backend FastAPI + Celery + Redis funcionando
- [x] Frontend Next.js 14 con TypeScript y App Router
- [x] Base de datos MySQL con Prisma ORM + SQLAlchemy
- [x] Autenticación con NextAuth.js
- [x] Dashboard con estadísticas en tiempo real

#### Scanners y Herramientas
- [x] 11 fases de escaneo implementadas
- [x] 15+ herramientas de seguridad integradas:
  - nmap, nikto, nuclei (9,000+ templates), ZAP
  - sqlmap, wpscan, dirb, gobuster, wapiti
  - testssl, sslyze, whatweb, wafw00f
  - subfinder, httpx, ffuf
- [x] Scanners especializados:
  - WordPress Scanner (plugins, themes, wp-config.php)
  - Laravel Scanner (.env, debug mode, rutas expuestas)
  - Node.js Scanner (package.json, sourcemaps, APIs)
- [x] Sistema de deduplicación de vulnerabilidades

#### Integración de IA
- [x] Soporte multi-proveedor:
  - OpenAI (GPT-4, GPT-4 Turbo)
  - Anthropic (Claude 3.5 Sonnet)
  - Google Gemini (1.5 Pro)
- [x] **Almacenamiento encriptado de API keys**
  - Encriptación Fernet por usuario
  - Columnas en tabla User: openaiApiKey, anthropicApiKey, googleApiKey
  - Backend recupera keys automáticamente
  - Frontend permite gestión de keys propias
- [x] Análisis inteligente de vulnerabilidades
- [x] Generación de recomendaciones contextuales
- [x] Prompts optimizados por tipo de vulnerabilidad

#### Gestión de Usuarios
- [x] **Sistema de roles**: SUPER_ADMIN, ADMIN, USER, VIEWER
- [x] **Multi-tenancy**: Aislamiento por organización
- [x] **Aislamiento de datos**:
  - Scans visibles solo para su creador
  - SUPER_ADMIN ve todos los scans
  - Endpoints por usuario
  - Scheduled scans por usuario
  - Reports por usuario
- [x] **API Keys por usuario**:
  - Cada usuario gestiona sus propias keys
  - Encriptación en base de datos
  - Sin restricciones por rol (todos pueden agregar)

#### Interface Moderna
- [x] Dashboard interactivo con gráficos
- [x] Sistema de notificaciones toast (reemplazó popups)
- [x] Filtros avanzados (URL, tags, estado, rango de fechas)
- [x] Búsqueda en tiempo real
- [x] Exportación PDF de reportes
- [x] Gestión de endpoints
- [x] Programación de scans recurrentes
- [x] Diseño responsive con Tailwind CSS
- [x] Componentes shadcn/ui

#### Seguridad
- [x] Encriptación de API keys con Fernet
- [x] Variable de entorno ENCRYPTION_KEY
- [x] Aislamiento de scans por usuario
- [x] Control de acceso basado en roles
- [x] Autenticación segura con bcrypt
- [x] Protección CSRF
- [x] Validación de inputs con Zod

---

## 🎯 Próximas Mejoras (v4.1)

### Performance
- [ ] Optimizar SQLMap (reducir timeouts)
- [ ] Cachear resultados de nuclei templates
- [ ] Paralelizar scanners independientes
- [ ] Implementar queue prioritization

### Scanners Avanzados
- [ ] Laravel Scanner profundo (storage/, telescope, horizon)
- [ ] NoSQLMap para MongoDB injection
- [ ] XXE (XML External Entity) Scanner
- [ ] SSRF (Server-Side Request Forgery) Scanner
- [ ] Scanner de APIs GraphQL

### Reportes
- [ ] Reportes consolidados multi-scan
- [ ] Comparación entre scans
- [ ] Gráficos de tendencias temporales
- [ ] Export a SARIF format
- [ ] Integration con JIRA/GitHub Issues

### Deduplicación
- [ ] Mejorar normalización de URLs
- [ ] Similarity score para agrupación
- [ ] Mostrar "found_by" con múltiples scanners
- [ ] Priorización por SCANNER_PRIORITY

---

## 🔧 Arquitectura Técnica

### Backend Stack
- **Framework**: FastAPI 0.104+
- **Task Queue**: Celery + Redis
- **Database**: MySQL 8.0 + SQLAlchemy
- **Authentication**: JWT tokens
- **Encryption**: cryptography (Fernet)

### Frontend Stack
- **Framework**: Next.js 14.2.15
- **Authentication**: NextAuth.js
- **UI**: Tailwind CSS + shadcn/ui
- **State**: React Server Components
- **API Client**: fetch con error handling

### Database Schema

**Key Tables:**
```sql
User (
  id, name, email, password, role, organization,
  openaiApiKey, anthropicApiKey, googleApiKey,  -- Encrypted
  isActive, canUseAI, maxScansPerDay
)

Scan (
  id, userId, target, status, aiProvider,
  createdAt, completedAt, totalVulnerabilities
)

Endpoint (
  id, userId, name, url, isActive,
  lastScannedAt, totalScans
)

ScheduledScan (
  id, userId, targetUrl, cronExpression,
  isActive, lastRunAt, nextRunAt
)
```

### API Endpoints

**Scans:**
- `POST /scans?user_id={id}` - Create scan
- `GET /scans?user_id={id}` - List user's scans
- `GET /scans/{id}` - Get scan details
- `POST /scans/{id}/cancel` - Cancel running scan

**Users:**
- `GET /users/{id}/api-keys` - Get encrypted keys
- `PUT /users/{id}/api-keys` - Update encrypted keys

**Endpoints:**
- `GET /endpoints?user_id={id}&user_role={role}` - List endpoints
- `POST /endpoints` - Create endpoint
- `DELETE /endpoints/{id}` - Delete endpoint

---

## 📁 Structure

```
vulnerabilidades/
├── backend/
│   ├── api_server.py           # Main FastAPI server
│   ├── celery_app.py           # Celery worker config
│   ├── encryption.py           # Fernet encryption
│   ├── database.py             # SQLAlchemy models
│   ├── vulnerability_deduplicator.py
│   ├── ai_vulnerability_analyzer.py
│   ├── scanners/               # Security tools
│   │   ├── nuclei_scanner.py
│   │   ├── zap_scanner.py
│   │   ├── wordpress_scanner.py
│   │   ├── laravel_scanner.py
│   │   └── ...
│   ├── migrations/             # Database migrations
│   │   └── 001_add_api_keys_to_user.sql
│   └── logs/
├── frontend/
│   ├── app/
│   │   ├── dashboard/          # Main app pages
│   │   │   ├── page.tsx        # Dashboard
│   │   │   ├── scans/          # Scans list & details
│   │   │   ├── new-scan/       # Create scan
│   │   │   ├── endpoints/      # Manage endpoints
│   │   │   └── settings/       # User settings
│   │   └── api/                # API routes
│   │       ├── scans/
│   │       ├── endpoints/
│   │       └── users/
│   ├── components/             # React components
│   └── lib/                    # Utilities
└── scripts/
    ├── install_tools.sh        # Install security tools
    ├── run_services.sh         # Start all services
    └── stop_services.sh        # Stop all services
```

---

## 🔑 Key Features Implemented

### 1. Multi-User Isolation
Every scan, endpoint, and scheduled scan is isolated per user. SUPER_ADMIN can see all data across all users.

### 2. Encrypted API Key Storage
API keys are encrypted using Fernet before storage. Each user manages their own keys for AI providers.

### 3. Role-Based Access Control
- **SUPER_ADMIN**: Full access, sees all scans
- **ADMIN**: Manage organization users and scans
- **USER**: Create scans, manage own endpoints
- **VIEWER**: Read-only access to scans

### 4. AI-Powered Analysis
Automatic vulnerability analysis with context-aware prompts. Supports multiple AI providers with encrypted key storage.

### 5. Advanced Deduplication
Smart grouping of similar vulnerabilities from multiple scanners, reducing noise in reports.

---

## 📝 Recent Changes (Dec 29, 2024)

### Implemented
1. **API Key Encryption System**
   - Created `encryption.py` with Fernet encryption
   - Added columns to User table: openaiApiKey, anthropicApiKey, googleApiKey
   - Backend endpoints for secure key management
   - Frontend Settings page for key configuration
   - Auto-retrieval of keys during scan creation

2. **User Isolation Improvements**
   - Removed role restrictions for API key management
   - All users can now manage their own encrypted keys
   - Scans filtered by user_id automatically
   - Endpoints filtered by user_id and user_role

3. **Simplified Endpoints**
   - Removed technology and database selection from endpoint form
   - Only name and URL required
   - Cleaned up unnecessary UI complexity

4. **Code Cleanup**
   - Removed temporary migration files
   - Consolidated start/stop scripts
   - Simplified README documentation
   - Cleaned unused .md files

### Fixed
1. Database migration for API key columns
2. Target validation (now accepts IPs and domains without protocol)
3. Scan creation from endpoints page
4. SUPER_ADMIN endpoint visibility

---

## 🚀 Deployment

### Operación Celery (colas, flags y logs)
- Worker recomendado (colas de escaneo y limpieza separadas):
  - `./venv/bin/python -m celery -A celery_app worker --loglevel=info --queues scans,cleanup --concurrency=2`
- Beat recomendado: `./venv/bin/python -m celery -A celery_app beat --loglevel=info`
- Broker/result backend: Redis en `redis://localhost:6379/0` (broker) y `redis://localhost:6379/1` (resultados) según celery_app.py.
- Prefetch y acks: `worker_prefetch_multiplier=1`, `task_acks_late=True`, `task_reject_on_worker_lost=True` ya configurados en celery_app.py.
- Logs: `logs/celery_worker.log`, `logs/celery_beat.log`; revisar en incidentes de tareas.
- Salud: `GET /health` expone `celery_workers` para verificar estado.

### Requirements
- Ubuntu 20.04+ / macOS
- Python 3.11+
- Node.js 18+
- MySQL 8.0+
- Redis 6.0+

### Production Setup

1. **Install Dependencies**
```bash
./scripts/install_tools.sh
```

2. **Configure Environment**
```bash
# Root .env (used by both backend and frontend)
cp .env.example .env
# Edit with production values (database, API keys, encryption key)
```

3. **Database Setup**
```bash
mysql -u user -p database < backend/database_structure.sql
mysql -u user -p database < backend/migrations/001_add_api_keys_to_user.sql
```

4. **Start Services**
```bash
./run_services.sh
```

5. **Verify**
- Backend: http://your-server:8000/health
- Frontend: http://your-server:3000
- API Docs: http://your-server:8000/docs

---

## 📞 Support

- **Logs**: Check `/backend/logs/` for error details
- **Health**: `GET /health` endpoint for service status
- **API Docs**: http://localhost:8000/docs for interactive documentation

---

**Status**: Production Ready ✅

