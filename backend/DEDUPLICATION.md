# 🔄 Sistema de Deduplicación de Vulnerabilidades

## Problema que Resuelve

Cuando usas múltiples scanners (Nuclei, OpenVAS, ZAP, SQLMap, Nikto, etc.), es común que **encuentren la misma vulnerabilidad** desde diferentes perspectivas:

**Ejemplo:**
```
Nuclei   → "SQL Injection en /login?username="
SQLMap   → "SQL Injection en /login (parameter: username)"
Wapiti   → "SQL Injection detected at /login"
```

**Sin deduplicación:** 3 vulnerabilidades en el reporte (duplicadas)
**Con deduplicación:** 1 vulnerabilidad con información combinada de 3 fuentes

---

## Cómo Funciona

### 1. **Hashing de Vulnerabilidades**

Cada vulnerabilidad se identifica por su "firma única":

```python
signature = f"{tipo}|{ubicación}|{parámetro}|{CVE}"
hash = MD5(signature)
```

**Ejemplo:**
```
Vuln 1: "sql_injection|/login|username|CVE-2023-12345"
Vuln 2: "sql_injection|/login?redirect=/|username|CVE-2023-12345"
        └─ Se limpia a: "/login" (sin query params)

Hash → MISMO HASH → SON LA MISMA VULNERABILIDAD
```

### 2. **Sistema de Prioridades**

No todos los scanners son igual de confiables. Usamos un sistema de prioridades:

| Scanner | Prioridad | Razón |
|---------|-----------|-------|
| **OpenVAS** | 10 | Más completo, 100K+ CVEs |
| **Nuclei** | 9 | 9K+ templates actualizados |
| **ZAP** | 8 | Estándar OWASP |
| **Trivy** | 8 | Experto en dependencias |
| **WPScan** | 7 | Experto en WordPress |
| **SQLMap** | 7 | Experto en SQL injection |
| **Nikto** | 6 | Bueno para servers |
| **Scanners custom** | 5 | Propios, menos probados |
| **Gobuster/Dirb** | 2 | Solo enumeración |

**Cuando hay duplicados:**
- Se usa la información del scanner con **mayor prioridad**
- Se mantiene rastreabilidad de todos los que lo encontraron

### 3. **Merge Inteligente**

Cuando se detectan duplicados, se combinan así:

#### ✅ **Severidad: Usar la Más Alta**
```python
Nuclei   → MEDIUM
SQLMap   → CRITICAL
Merged   → CRITICAL  # Se toma la más alta
```

#### ✅ **Descripciones: Combinar**
```python
Primary   → "SQL injection allows data extraction"
Secondary → "Time-based blind SQL injection detected"
Merged    → {
    'description': "SQL injection allows data extraction",
    'additional_info': "Time-based blind SQL injection detected"
}
```

#### ✅ **CVEs: Unir Todos**
```python
Nuclei → ['CVE-2023-12345']
OpenVAS → ['CVE-2023-12345', 'CVE-2023-67890']
Merged → ['CVE-2023-12345', 'CVE-2023-67890']  # Sin duplicados
```

#### ✅ **Found By: Rastrear Todas las Fuentes**
```python
Merged → {
    'found_by': ['nuclei', 'sqlmap', 'wapiti'],
    'description': 'SQL Injection...',
    'severity': 'CRITICAL'
}
```

#### ✅ **Comandos de Testing: Combinar**
```python
Primary   → "sqlmap -u https://target.com/login --risk=3"
Secondary → "curl -X POST https://target.com/login -d \"username='OR'1'='1\""
Merged    → "sqlmap -u https://target.com/login --risk=3

             # Alternative from wapiti:
             curl -X POST https://target.com/login -d \"username='OR'1'='1\""
```

---

## Ejemplo Práctico

### Input (Vulnerabilidades Originales):

```json
[
  {
    "type": "SQL Injection",
    "severity": "HIGH",
    "url": "https://example.com/login",
    "parameter": "username",
    "description": "SQL injection found by SQLMap",
    "scanner": "sqlmap"
  },
  {
    "type": "SQL Injection",
    "severity": "CRITICAL",
    "url": "https://example.com/login?redirect=/",
    "parameter": "username",
    "description": "SQL injection with CVE",
    "cve": ["CVE-2023-12345"],
    "scanner": "nuclei"
  },
  {
    "type": "XSS",
    "severity": "MEDIUM",
    "url": "https://example.com/search",
    "parameter": "q",
    "description": "Reflected XSS",
    "scanner": "zap"
  }
]
```

### Output (Después de Deduplicación):

```json
[
  {
    "type": "SQL Injection",
    "severity": "CRITICAL",  // ← Tomó la más alta
    "url": "https://example.com/login",
    "parameter": "username",
    "description": "SQL injection with CVE",
    "additional_info": "SQL injection found by SQLMap",
    "cve": ["CVE-2023-12345"],
    "found_by": ["nuclei", "sqlmap"],  // ← RASTREABILIDAD
    "scanner": "nuclei"  // ← Scanner con mayor prioridad
  },
  {
    "type": "XSS",
    "severity": "MEDIUM",
    "url": "https://example.com/search",
    "parameter": "q",
    "description": "Reflected XSS",
    "found_by": ["zap"],
    "scanner": "zap"
  }
]
```

**Resultado:**
- Original: 3 vulnerabilidades
- Deduplicado: 2 vulnerabilidades (1 duplicado eliminado)
- Tasa de deduplicación: 33.3%

---

## Visualización en el Reporte

Cuando se imprime la vulnerabilidad, se ve así:

```
[1] 🚨 SQL Injection
    Severity: CRITICAL
    Found by: nuclei, sqlmap (merged from 2 sources)  ← NUEVO
    SQL injection with CVE

    🔍 Verification Command:
    sqlmap -u https://example.com/login --risk=3

    # Alternative from sqlmap:
    curl -X POST https://example.com/login -d "username='OR'1'='1"

    📁 Evidence: sqlmap_scan.json, nuclei_scan.json
────────────────────────────────────────────────────────────────
```

---

## Estadísticas

Al final del scan, verás:

```
[*] Extracting vulnerabilities from scan results...
[*] Deduplicating vulnerabilities from multiple scanners...
[✓] Removed 5 duplicate(s) - 12 unique vulnerabilities remain
    Deduplication rate: 29.4%
```

---

## Casos Especiales

### 1. **Misma vulnerabilidad, diferentes parámetros**
```
/login?username=admin  → Parámetro: username
/login?password=admin  → Parámetro: password

Resultado: 2 vulnerabilidades DIFERENTES (diferentes parámetros)
```

### 2. **Misma vulnerabilidad, diferentes endpoints**
```
/api/v1/users  → SQL Injection
/api/v2/users  → SQL Injection

Resultado: 2 vulnerabilidades DIFERENTES (diferentes ubicaciones)
```

### 3. **Mismo tipo, mismo lugar, sin parámetro**
```
Missing Security Headers (scanner: nikto)
Missing Security Headers (scanner: zap)

Resultado: 1 vulnerabilidad MERGED (mismo tipo + ubicación)
```

---

## Configuración

### Ajustar Prioridades

Edita `vulnerability_deduplicator.py`:

```python
SCANNER_PRIORITY = {
    'openvas': 10,
    'nuclei': 9,
    'mi_scanner_custom': 11,  # ← Más alta prioridad
    # ...
}
```

### Deshabilitar Deduplicación

En `owasp_auditor.py`, simplemente no importes el deduplicador:

```python
# from vulnerability_deduplicator import deduplicate_vulnerabilities
DEDUPLICATOR_AVAILABLE = False
```

---

## Beneficios

✅ **Reportes más limpios:** Sin duplicados confusos
✅ **Información completa:** Combina datos de múltiples fuentes
✅ **Rastreabilidad:** Sabes qué scanner encontró qué
✅ **Priorización correcta:** Usa la severidad más alta
✅ **Ahorro de tiempo:** Menos vulnerabilidades falsas para revisar

---

## Testing

Ejecuta el deduplicador standalone:

```bash
cd /Users/saloaun/vulnerabilidades/backend
python3 vulnerability_deduplicator.py
```

Verás el ejemplo de prueba con estadísticas.

---

## Integración con Celery

El deduplicador se ejecuta **automáticamente** después de que todas las fases del scan terminan, justo antes de generar el reporte final.

No requiere configuración adicional.
