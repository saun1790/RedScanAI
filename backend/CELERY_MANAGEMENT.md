# 🔧 Gestión de Celery Worker

## ⚠️ Problema Común

Si los scans se quedan en "queued" o se reinician al 80%, probablemente hay workers de Celery corriendo desde el directorio incorrecto.

## ✅ Solución: Usar el Script de Reinicio

Siempre usa este comando para reiniciar Celery:

```bash
cd /Users/saloaun/vulnerabilidades/backend
./restart_celery.sh
```

Este script:
1. ✅ Mata TODOS los workers antiguos (incluso los del directorio equivocado)
2. ✅ Verifica que Redis esté corriendo
3. ✅ Inicia un worker nuevo desde el directorio correcto
4. ✅ Verifica que se inició correctamente

## 📋 Comandos Útiles

### Verificar estado del worker:
```bash
celery -A celery_app inspect active
```

### Ver logs en tiempo real:
```bash
tail -f logs/celery_worker.log
```

### Verificar qué workers están corriendo:
```bash
ps aux | grep "celery -A celery_app"
```

### Detener todos los workers:
```bash
pkill -9 -f "celery -A celery_app"
```

## 🐛 Por Qué Pasó el Problema

El comando `celery` en tu PATH apunta a otro proyecto:
```
/Users/saloaun/glpi-docker/wordpress-blog-manager/venv/bin/celery
```

Cuando corres el script `start_celery_worker.sh`, aunque cambia al directorio correcto, ejecuta el binario `celery` del PATH, que usa el venv equivocado.

**Solución:** Los scripts ahora usan `python3 -m celery` en lugar de `celery` directamente.

## 🚀 Inicio Recomendado

### Backend API:
```bash
cd /Users/saloaun/vulnerabilidades/backend
python3 api_server.py
```

### Celery Worker:
```bash
cd /Users/saloaun/vulnerabilidades/backend
./restart_celery.sh
```

### Redis (si no está corriendo):
```bash
brew services start redis
```

## ⚡ Troubleshooting

### Los scans se quedan en "queued":
```bash
./restart_celery.sh
```

### Los scans se reinician al 80%:
```bash
./restart_celery.sh
```

### Error "ModuleNotFoundError: No module named 'database'":
```bash
./restart_celery.sh
```

**Regla de oro:** Cuando tengas problemas con Celery, reinicia con `./restart_celery.sh`
