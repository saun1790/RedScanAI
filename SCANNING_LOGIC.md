# 🎯 SISTEMA DE ESCANEO: LÓGICA DE DETECCIÓN Y ESPECIALIZACIÓN

## 📊 Resumen Ejecutivo

El sistema implementa una arquitectura **híbrida inteligente**:
- ✅ **Escaners generales**: SIEMPRE se ejecutan (para cualquier sitio)
- 🎯 **Escaners especializados**: Se ejecutan SOLO si detectan su tecnología
- 🔍 **Auto-detección**: Si el usuario NO especifica tecnología, se detecta automáticamente
- 🎨 **Manual**: Si el usuario especifica tecnología, se respeta su elección

---

## 🔍 CASO 1: Usuario NO selecciona ninguna tecnología

**¿Qué sucede?**
```
1. ✅ Se ejecutan TODOS los escaners generales
2. 🔍 Se ejecuta auto-detección de tecnologías
3. 🎯 Se ejecutan escaners especializados según lo detectado
4. 🔍 Scaners v6.0 intentan auto-detectar (retornan [] si no encuentran)
```

**Ejemplo:**
```
Sitio: https://example.com (WordPress con MySQL)

FASE 0: Detección Inteligente
  ✓ GenericWebScanner → SIEMPRE (headers, cookies, SSL, .env, etc)
  ✓ TechDetector → Auto-detecta WordPress, PHP, MySQL
  ✓ WordPress detectado → WordPressScanner se ejecuta
  ✓ PHP/MySQL → LaravelScanner se ejecuta (detecta que NO es Laravel)
  ✓ Node.js NO detectado → NodeJSScanner se salta

FASE 10: Inyecciones Avanzadas
  ✓ NoSQLScanner → Intenta detectar MongoDB/Redis (retorna [] si no hay)
  ✓ XXEScanner → Busca endpoints XML (retorna [] si no hay)
  ✓ SSTIScanner → Busca template engines (retorna [] si no hay)
  ✓ GraphQLScanner → Busca /graphql (retorna [] si no hay)

FASE 11: Frameworks
  ✓ SpringBootScanner → Auto-detecta (retorna [] si no es Spring)
  ✓ DjangoScanner → Auto-detecta (retorna [] si no es Django)
  ✓ FlaskScanner → Auto-detecta (retorna [] si no es Flask)
```

**Resultado**: Cobertura completa sin desperdiciar tiempo en tecnologías inexistentes.

---

## 🎨 CASO 2: Usuario selecciona "WordPress"

**¿Qué sucede?**
```
1. ✅ Se ejecutan TODOS los escaners generales (igual que caso 1)
2. ⚠️  NO se ejecuta auto-detección (se usa selección del usuario)
3. 🎯 Se ejecuta SOLO WordPressScanner
4. 🔍 Scaners v6.0 SÍ se ejecutan (auto-detección interna)
```

**Ejemplo:**
```
Sitio: https://example.com
Usuario selecciona: "WordPress"

FASE 0: Detección Inteligente
  ✅ GenericWebScanner → SIEMPRE SE EJECUTA
     - Security headers
     - SSL/TLS
     - Cookies (httponly, secure, samesite)
     - Directory listing
     - .env / .git exposure
     - Admin panels
     - robots.txt / sitemap.xml
  
  ⚠️  TechDetector → SALTADO (usuario especificó tecnología)
  
  ✅ WordPress especificado → WordPressScanner se ejecuta
     - wp-admin
     - wp-json API
     - Plugin enumeration
     - Theme vulnerabilities
  
  ❌ Laravel NO especificado → LaravelScanner se salta
  ❌ Node.js NO especificado → NodeJSScanner se salta

FASE 2: Vulnerability Scanning
  ✅ Nikto → SIEMPRE (escaneo genérico)

FASE 3: Injection Testing
  ✅ SQLi básico → SIEMPRE
  ✅ XSS básico → SIEMPRE

FASE 8: Advanced Tools
  ✅ SQLMap → SIEMPRE (optimizado, 5-7 min)
  ✅ ZAP → SIEMPRE (si disponible)

FASE 9: Nuclei
  ✅ Nuclei → SIEMPRE (9000+ templates)

FASE 10: Inyecciones Avanzadas
  ✅ NoSQLScanner → SE EJECUTA (auto-detecta internamente)
  ✅ XXEScanner → SE EJECUTA (busca endpoints XML)
  ✅ SSTIScanner → SE EJECUTA (busca templates)
  ✅ GraphQLScanner → SE EJECUTA (busca /graphql)

FASE 11: Frameworks
  ✅ SpringBootScanner → SE EJECUTA (auto-detecta)
  ✅ DjangoScanner → SE EJECUTA (auto-detecta)
  ✅ FlaskScanner → SE EJECUTA (auto-detecta)
```

**Resultado**: WordPress + escaneo completo de seguridad general + auto-detección de otros vectores.

---

## 🎯 CASO 3: Usuario selecciona "Laravel" + "MySQL"

**¿Qué sucede?**
```
1. ✅ Escaners generales SIEMPRE
2. ✅ LaravelScanner se ejecuta (especificado)
3. ✅ SQLMap recibe database_type="MySQL" (más rápido)
4. 🔍 Otros scaners v6.0 auto-detectan
```

**Ejemplo:**
```
Sitio: https://api.example.com
Usuario selecciona: "Laravel", "MySQL"

FASE 0:
  ✅ GenericWebScanner → SIEMPRE (headers, cookies, .env, etc)
  ⚠️  TechDetector → SALTADO
  ✅ LaravelScanner → EJECUTADO
     - .env exposure
     - storage/ permissions
     - Telescope/Horizon
     - Debug mode
     - storage/logs/
     - composer.json
  ❌ WordPress → NO ejecutado
  ❌ Node.js → NO ejecutado

FASE 8:
  ✅ SQLMap → database_type="MySQL" (5-7 min, usa --dbms mysql)

FASE 10:
  ✅ NoSQLScanner → Busca MongoDB (probablemente retorna [])
  ✅ GraphQLScanner → Busca /graphql (puede encontrar algo)

FASE 11:
  ❌ SpringBoot → Detecta que NO es Spring (retorna [])
  ❌ Django → Detecta que NO es Django (retorna [])
  ❌ Flask → Detecta que NO es Flask (retorna [])
```

**Resultado**: Laravel exhaustivo + MySQL optimizado + cobertura general.

---

## 📋 CATEGORIZACIÓN DE ESCANERS

### 🟢 ESCANERS GENERALES (SIEMPRE SE EJECUTAN)

**Fase 0:**
- ✅ `GenericWebScanner` - Security headers, SSL, cookies, directory listing, .env

**Fase 2:**
- ✅ `Nikto` - Web server vulnerabilities

**Fase 3:**
- ✅ SQLi básico
- ✅ XSS básico
- ✅ Command injection básico

**Fase 5:**
- ✅ Directory enumeration (gobuster/dirb)

**Fase 7:**
- ✅ API testing (REST endpoints)

**Fase 8:**
- ✅ WAF detection
- ✅ ZAP scan (si disponible)
- ✅ SQLMap optimizado (5-7 min)
- ✅ OpenVAS (si disponible)

**Fase 9:**
- ✅ Nuclei (9000+ templates)

---

### 🔵 ESCANERS ESPECIALIZADOS (CONDICIONALES)

**Se ejecutan SI:**
- Usuario especifica tecnología, O
- Auto-detección la encuentra

**Fase 0 Specialized:**
- 🎯 `WordPressScanner` - Solo si WordPress detectado/especificado
- 🎯 `LaravelScanner` - Solo si Laravel/PHP detectado/especificado  
- 🎯 `NodeJSScanner` - Solo si React/Vue/Node detectado/especificado

---

### 🟡 ESCANERS v6.0 (AUTO-DETECCIÓN INTELIGENTE)

**Se ejecutan SIEMPRE pero retornan [] si no detectan su tecnología:**

**Fase 10 - Inyecciones Avanzadas:**
- 🔍 `NoSQLScanner` - Intenta detectar MongoDB/Redis/CouchDB
- 🔍 `XXEScanner` - Busca endpoints XML/SOAP
- 🔍 `SSTIScanner` - Busca Jinja2/Twig/Smarty/etc
- 🔍 `GraphQLScanner` - Busca /graphql, /api/graphql

**Fase 11 - Frameworks:**
- 🔍 `SpringBootScanner` - Busca /actuator, Whitelabel errors
- 🔍 `DjangoScanner` - Busca /admin/, csrftoken cookie
- 🔍 `FlaskScanner` - Busca Werkzeug, session cookie

**Comportamiento:**
```python
# Ejemplo: NoSQLScanner
def scan(self):
    # 1. Intenta detectar NoSQL
    self.detect_nosql_type()
    
    # 2. Si NO detecta, retorna []
    if not self.injection_points:
        print("[i] No injection points found")
        return []
    
    # 3. Si SÍ detecta, ejecuta tests
    self.test_mongodb_injection()
    return self.vulnerabilities  # Puede ser [] o [vuln1, vuln2...]
```

---

## 🎬 FLUJO COMPLETO DE DECISIÓN

```
┌─────────────────────────────────────────────────┐
│ INICIO: Usuario inicia escaneo                 │
└───────────────┬─────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────────────┐
│ ¿Usuario especificó tecnologías?               │
└───────┬─────────────────────────┬───────────────┘
        │ NO                      │ SÍ
        ▼                         ▼
┌──────────────────┐    ┌──────────────────────┐
│ Auto-detección   │    │ Usar especificadas   │
│ (TechDetector)   │    │ (self.technologies)  │
└────────┬─────────┘    └──────────┬───────────┘
         │                         │
         └────────┬────────────────┘
                  ▼
┌─────────────────────────────────────────────────┐
│ ESCANERS GENERALES (SIEMPRE)                   │
│ ✅ GenericWebScanner                            │
│ ✅ Nikto, SQLi, XSS, Directory enum             │
│ ✅ SQLMap, ZAP, Nuclei                          │
└───────────────┬─────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────────────┐
│ ESCANERS ESPECIALIZADOS (CONDICIONALES)        │
│ 🎯 WordPress → Si detectado/especificado        │
│ 🎯 Laravel → Si detectado/especificado          │
│ 🎯 Node.js → Si detectado/especificado          │
└───────────────┬─────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────────────┐
│ ESCANERS v6.0 (AUTO-DETECCIÓN INTERNA)         │
│ 🔍 NoSQL → Intenta detectar, retorna [] si no  │
│ 🔍 XXE → Busca XML, retorna [] si no           │
│ 🔍 SSTI → Busca templates, retorna [] si no    │
│ 🔍 GraphQL → Busca endpoints, retorna [] si no │
│ 🔍 Spring/Django/Flask → Auto-detectan          │
└───────────────┬─────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────────────┐
│ ANÁLISIS Y REPORTE                              │
│ ✅ Deduplicación de vulnerabilidades            │
│ ✅ IA prioriza y genera exploits                │
│ ✅ PDF report generado                          │
└─────────────────────────────────────────────────┘
```

---

## 💡 VENTAJAS DE ESTE DISEÑO

### ✅ Cobertura Completa
- Escaneo general funciona para CUALQUIER sitio web
- No importa la tecnología, se detectan issues básicos

### ✅ Eficiencia
- SQLMap optimizado: 5-7 min (era 15-20 min)
- Scaners especializados solo si relevante
- Scaners v6.0 se saltan rápido si no detectan (2-5 segundos)

### ✅ Flexibilidad
- Usuario puede forzar tecnología específica
- O dejar que el sistema auto-detecte
- Siempre hay un safety net de escaneo general

### ✅ Escalabilidad
- Agregar nuevo scanner especializado es fácil
- Solo necesita método `detect_X()` que retorne bool
- Se integra automáticamente en el flujo

---

## 📊 TIEMPO ESTIMADO POR CASO

### Sitio genérico (sin tecnología específica)
```
- Escaners generales: 8-12 min
- Auto-detección: 30 seg
- Scaners v6.0 (no detectan): 1-2 min
TOTAL: ~10-15 minutos
```

### Sitio WordPress
```
- Escaners generales: 8-12 min
- WordPressScanner: 3-5 min
- Scaners v6.0: 1-2 min
TOTAL: ~12-20 minutos
```

### Sitio Laravel + MySQL
```
- Escaners generales: 8-12 min
- LaravelScanner (v6.0): 2-3 min
- SQLMap (optimizado con --dbms): 5-7 min
- Scaners v6.0: 1-2 min
TOTAL: ~16-25 minutos
```

---

## 🔧 CONFIGURACIÓN RECOMENDADA

### Para pruebas rápidas
```json
{
  "technologies": ["WordPress"],
  "aggressive": false,
  "skip_slow_scans": true
}
```

### Para auditoría completa
```json
{
  "technologies": [],  // Auto-detectar
  "aggressive": true,
  "database": "MySQL",
  "use_ai": true
}
```

### Para sitio específico conocido
```json
{
  "technologies": ["Laravel", "Vue"],
  "database": "PostgreSQL",
  "aggressive": false
}
```

---

## ❓ PREGUNTAS FRECUENTES

**P: ¿Se desperdicia tiempo probando tecnologías que no existen?**
R: NO. Los scaners v6.0 detectan rápido (2-5 seg) si su tecnología no está presente y retornan [].

**P: ¿Si especifico WordPress, se ignora Laravel aunque exista?**
R: SÍ en Fase 0 (scaners especializados), pero NO en Fase 10/11 (scaners v6.0 auto-detectan).

**P: ¿Los escaners generales se pueden desactivar?**
R: NO. Son fundamentales para cualquier sitio (headers, cookies, SSL, .env, etc).

**P: ¿Cómo sé qué tecnologías especificar?**
R: Deja vacío `technologies: []` y el sistema auto-detecta. Solo especifica si SABES con certeza.

**P: ¿SQLMap siempre tarda 15-20 minutos?**
R: NO más. Ahora está optimizado: 5-7 min con --technique=B, --dbms específico, y menos targets.

---

**Última actualización**: v6.0 - 28 Diciembre 2025
