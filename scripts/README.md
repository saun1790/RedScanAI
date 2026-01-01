# Service Management Scripts

Scripts para iniciar, detener y reiniciar los servicios de OpenPenTest.

## Modos de Ejecución

### Desarrollo (Development)
- **Frontend**: Hot reload habilitado (`npm run dev`)
- **Backend**: Auto-reload con `--reload` flag
- **Uso**: Desarrollo local, cambios se reflejan automáticamente

### Producción (Production)
- **Frontend**: Build optimizado (`npm run build` + `npm run start`)
- **Backend**: 4 workers para concurrencia, sin auto-reload
- **Uso**: Despliegue en producción, máximo performance

---

## Comandos

### Iniciar todos los servicios

```bash
# Modo desarrollo (por defecto)
./run_services.sh

# Modo producción
./run_services.sh --production
./run_services.sh -p
```

### Detener todos los servicios

```bash
./stop_services.sh
```

### Reiniciar servicios

```bash
# Reiniciar todo en modo desarrollo
./restart_services.sh

# Reiniciar todo en modo producción
./restart_services.sh --production

# Reiniciar solo el backend
./restart_services.sh --backend

# Reiniciar solo el frontend
./restart_services.sh --frontend

# Reiniciar solo Celery
./restart_services.sh --celery

# Combinaciones
./restart_services.sh --backend --production
```

---

## Comparación de Modos

| Aspecto | Development | Production |
|---------|-------------|------------|
| **Frontend** | `npm run dev` | `npm run build && npm run start` |
| **Backend** | 1 worker + reload | 4 workers, no reload |
| **Hot Reload** | ✅ Sí | ❌ No |
| **Performance** | Normal | Optimizado |
| **Build Time** | Inmediato | ~30-60s inicial |
| **RAM Usage** | ~1-2 GB | ~2-4 GB |
| **Uso** | Desarrollo local | Servidor producción |

---

## Servicios Iniciados

Cuando ejecutas `run_services.sh`, se inician:

1. **Backend API** (Puerto 8000)
   - FastAPI con uvicorn
   - Validación JWT
   - Logs: `backend/logs/uvicorn.log`

2. **Celery Worker + Beat** (Background)
   - Procesamiento de escaneos
   - Scheduler integrado
   - Logs: `backend/logs/celery_worker.log`

3. **Frontend** (Puerto 3000)
   - Next.js 14 con App Router
   - NextAuth authentication
   - Logs: `backend/logs/frontend.log`

4. **Redis** (Puerto 6379)
   - Debe estar corriendo previamente
   - Cola de tareas de Celery

---

## Troubleshooting

### Puerto 8000 o 3000 ya en uso
Los scripts detectan y matan procesos existentes automáticamente.

### Redis no está corriendo
```bash
# macOS
brew services start redis

# Linux
sudo systemctl start redis
```

### Error "npm run build" en producción
Asegúrate de que todas las dependencias estén instaladas:
```bash
cd frontend && npm install
```

### Backend no inicia
Verifica el virtualenv:
```bash
cd backend
source venv/bin/activate
pip install -r requirements.txt
```

---

## Variables de Entorno

Los scripts leen la variable `NODE_ENV`:

```bash
# Forzar modo producción
export NODE_ENV=production
./run_services.sh

# O usar el flag
./run_services.sh --production
```

---

## Logs

Todos los logs se guardan en `backend/logs/`:
- `uvicorn.log` - Backend API
- `celery_worker.log` - Celery worker
- `frontend.log` - Frontend Next.js

Ver logs en tiempo real:
```bash
tail -f backend/logs/uvicorn.log
tail -f backend/logs/celery_worker.log
tail -f backend/logs/frontend.log
```

---

## Proceso de Deployment en Producción

1. **Build del frontend**:
   ```bash
   cd frontend
   npm run build
   ```

2. **Iniciar servicios en modo producción**:
   ```bash
   cd scripts
   ./run_services.sh --production
   ```

3. **Verificar servicios**:
   ```bash
   curl http://localhost:8000/health
   curl http://localhost:3000
   ```

4. **Configurar systemd** (opcional):
   Ver `INSTALLATION.md` para configuración de servicios systemd en Linux.

---

## Ayuda

```bash
./restart_services.sh --help
```
