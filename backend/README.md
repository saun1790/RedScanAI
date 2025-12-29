# 🚀 OPT - OpenPenTest: Inicio Rápido

## ✅ Sistema Completamente Migrado a Celery + Redis

La arquitectura ha sido exitosamente migrada de `asyncio` a **Celery + Redis** con las siguientes mejoras:

- ✅ **Colas Persistentes**: Los scans sobreviven reinicios del sistema
- ✅ **Auto-Retry**: Reintentos automáticos en caso de error (máx 3)
- ✅ **Sin Límites Artificiales**: Escalabilidad real sin límites hardcoded
- ✅ **Cleanup Automático**: Scans zombie se limpian cada 30 minutos
- ✅ **Monitoreo**: Dashboard Flower para visualizar todo en tiempo real
- ✅ **Cancelación Robusta**: Celery revoke para detener tareas

---

## 🎯 INICIO RÁPIDO (30 segundos)

### Opción 1: Iniciar TODO el stack de una vez

```bash
cd /Users/saloaun/vulnerabilidades/backend
./start_all.sh
```

**Esto inicia automáticamente:**
- ✅ Redis (si no está corriendo)
- ✅ Celery Worker (2 workers concurrentes)
- ✅ Celery Beat (scheduler para cleanup)
- ✅ Flower Dashboard (http://localhost:5555)
- ✅ FastAPI Backend (http://localhost:8000)

**Para detener todo:** Presiona `Ctrl+C`

---

## 📊 URLs Importantes

| Servicio | URL | Descripción |
|----------|-----|-------------|
| **Backend API** | http://localhost:8000 | API principal |
| **API Docs** | http://localhost:8000/docs | Documentación interactiva |
| **Flower** | http://localhost:5555 | Dashboard de monitoreo Celery |
| **Frontend** | http://localhost:3000 | Aplicación Next.js |
| **Health Check** | http://localhost:8000/health | Estado del sistema |

---

## 🔧 Opción 2: Iniciar Componentes Individuales

Si prefieres control granular:

```bash
# 1. Redis
brew services start redis

# 2. Celery Worker (IMPORTANTE: desde el directorio backend)
cd /Users/saloaun/vulnerabilidades/backend
./start_celery_worker.sh

# 3. Celery Beat (opcional - para cleanup automático)
./start_celery_beat.sh

# 4. Flower (opcional - para monitoreo)
./start_flower.sh

# 5. Backend API
python3 api_server.py

# 6. Frontend (en otra terminal)
cd /Users/saloaun/vulnerabilidades/frontend
npm run dev
```

---

## 🧪 TEST RÁPIDO

### 1. Verificar que todo funciona:

```bash
# Health check
curl http://localhost:8000/health | python3 -m json.tool
```

**Respuesta esperada:**
```json
{
  "status": "healthy",
  "active_scans": 0,
  "total_scans": X,
  "celery_workers": 1,
  "redis_connected": true
}
```

### 2. Crear un scan de prueba:

```bash
python3 -c "
import requests, json
response = requests.post('http://localhost:8000/scans', json={
    'target': 'https://httpbin.org',
    'use_ai': False,
    'ai_provider': 'none',
    'ai_api_key': None,
    'options': {}
})
print(json.dumps(response.json(), indent=2))
"
```

### 3. Ver en Flower:

Abre http://localhost:5555 y verás el scan ejecutándose en tiempo real.

---

## 📝 Logs

Todos los logs se guardan en `./logs/`:

```bash
# Ver logs del worker
tail -f logs/celery_worker.log

# Ver logs del backend
tail -f logs/api_server.log

# Ver logs del scheduler
tail -f logs/celery_beat.log

# Ver logs de Flower
tail -f logs/flower.log
```

---

## 🔥 Comandos Útiles

```bash
# Ver workers activos
celery -A celery_app inspect active

# Ver tareas programadas
celery -A celery_app inspect scheduled

# Ver stats
celery -A celery_app inspect stats

# Revocar tarea específica
celery -A celery_app revoke {task_id} --terminate

# Purgar todas las colas
celery -A celery_app purge

# Reiniciar workers
pkill -HUP -f "celery worker"

# Detener todo
pkill -9 -f "celery|uvicorn"
```

---

## 🛠️ Troubleshooting

### Problema 1: "No celery workers available"

**Diagnóstico:**
```bash
ps aux | grep celery
```

**Solución:**
```bash
cd /Users/saloaun/vulnerabilidades/backend
./start_celery_worker.sh
```

---

### Problema 2: Scans stuck en "queued"

**Diagnóstico:**
```bash
# Ver health
curl http://localhost:8000/health | python3 -m json.tool

# Ver Flower dashboard
open http://localhost:5555
```

**Posibles causas:**
1. Worker no está corriendo → Iniciar worker
2. Redis no está corriendo → `brew services start redis`
3. Error en la tarea → Ver logs: `tail -f logs/celery_worker.log`

---

### Problema 3: "ModuleNotFoundError: No module named 'database'"

**Causa:** Worker no encuentra los módulos Python

**Solución:** Los scripts de inicio ahora configuran automáticamente `PYTHONPATH`. Si inicias manualmente:

```bash
cd /Users/saloaun/vulnerabilidades/backend
export PYTHONPATH=$(pwd):$PYTHONPATH
celery -A celery_app worker --loglevel=info --concurrency=2 --queues=scans
```

---

### Problema 4: Port 8000 already in use

**Solución:**
```bash
lsof -ti:8000 | xargs kill -9
```

---

## 🎯 Diferencias con el Sistema Anterior

| Aspecto | ❌ Antes (asyncio) | ✅ Ahora (Celery) |
|---------|------------------|-------------------|
| **Estado** | En memoria (se pierde) | Persistente en Redis |
| **Cola** | asyncio.create_task | Celery + Redis |
| **Retry** | Manual | Automático (3x con backoff) |
| **Límite** | 3 scans (hardcoded) | Ilimitado (configurable) |
| **Cleanup** | Manual | Automático (cada 30 min) |
| **Monitoreo** | ❌ No | ✅ Flower dashboard |
| **Cancelación** | Frágil (flag) | Robusta (Celery revoke) |
| **Logs** | stdout | Archivos + dashboard |

---

## ⚙️ Configuración Avanzada

### Ajustar concurrencia de workers:

Edita `start_celery_worker.sh` o `start_all.sh`:

```bash
--concurrency=2  # Cambia a 4, 8, etc.
```

### Ajustar timeout de scans:

Edita `celery_app.py`:

```python
task_soft_time_limit=7200,  # 2 horas (en segundos)
task_time_limit=7500,       # 2h 5min
```

### Ajustar cleanup frequency:

Edita `celery_app.py`:

```python
'cleanup-zombie-scans': {
    'task': 'celery_app.cleanup_zombie_scans',
    'schedule': crontab(minute='*/30'),  # Cada 30 min
},
```

---

## 📚 Documentación Adicional

- **Arquitectura completa**: Ver `README_CELERY.md`
- **API Docs**: http://localhost:8000/docs
- **Celery Docs**: https://docs.celeryq.dev/
- **Flower Docs**: https://flower.readthedocs.io/

---

## ✅ Todo Listo

El sistema está **100% funcional** y **listo para producción**.

Para usar con **mercurio.cajamag.com.co**:

```bash
# 1. Iniciar servicios
./start_all.sh

# 2. Crear scan desde el frontend
# http://localhost:3000/dashboard/scans

# 3. Monitorear en Flower
# http://localhost:5555
```

**¡Disfruta del nuevo sistema!** 🚀
