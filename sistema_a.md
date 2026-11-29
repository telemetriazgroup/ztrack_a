# ZTRACK A — Documentación del sistema, virtualización y validación

**Proyecto:** `ztrack_a`  
**Versión API:** 2.0.0  
**Fecha de auditoría:** 2026-11-27  
**Entorno validado:** Docker Compose (API + batch + Redis + MongoDB + Prometheus + Grafana) + suite `pytest`

---

## 1. Resumen ejecutivo

**ZTRACK A** es un sistema de telemetría IoT **bidireccional** (recepción de tramas + despacho de comandos) para flotas **TermoKing**, **Túnel** y **Starcool**, con paneles web de flota y control de la máquina **Cerro Prieto**.

| Capacidad | Estado validado |
|-----------|-----------------|
| Ingesta HTTP TermoKing / Túnel / Starcool | OK (smoke Docker) |
| Despacho de comando en la respuesta del POST | OK |
| Buffer Redis → batch → MongoDB | OK (cola vacía tras ingestas) |
| Panel flota `/dashboard/` + API | OK |
| Panel Cerro Prieto `/cerro-prieto/` + API | OK |
| Health / métricas / Prometheus / Grafana | OK |
| Suite unitaria/integración | **63 PASS / 20 FAIL** (desalineación tests ↔ código) |

---

## 2. Stack tecnológico

| Capa | Tecnología |
|------|------------|
| Runtime | Python 3.12 |
| API | FastAPI 0.115 + Pydantic 2 |
| Servidor | Gunicorn + Uvicorn workers |
| Persistencia | MongoDB (PyMongo async 4.10) |
| Cola / cache | Redis 7 |
| Auth dispositivos | Seguridad progresiva (`X-Device-Key`, bcrypt) — opcional |
| Métricas | prometheus-client + Prometheus 2.52 + Grafana 10.4 |
| Contenedores | Docker multi-stage + Compose |
| Tests | pytest + pytest-asyncio + httpx |

**No usa:** MQTT, Kafka, Celery, SQL.

---

## 3. Arquitectura

```mermaid
flowchart LR
  subgraph dispositivos [Dispositivos IoT]
    TK[TermoKing]
    TU[Túnel]
    SC[Starcool]
  end

  subgraph edge [HTTP]
    API[FastAPI :9050]
  end

  subgraph buffer [Buffer]
    R[(Redis cola)]
    BW[batch_writer]
  end

  subgraph data [Datos]
    M[(MongoDB)]
  end

  subgraph ui [Paneles]
    DASH[/dashboard/]
    CP[/cerro-prieto/]
  end

  subgraph obs [Observabilidad]
    PR[Prometheus :9090]
    GR[Grafana :9200]
  end

  TK -->|POST /TermoKing/| API
  TU -->|POST /Tunel/| API
  SC -->|POST /Starcool/| API
  API -->|enqueue trama| R
  API -->|sync dispositivos + pull comando| M
  API -->|comando en JSON| TK
  R --> BW --> M
  DASH --> API
  CP --> API
  PR -->|scrape /metrics| API
  GR --> PR
```

### Flujo de telemetría + comando (núcleo)

```mermaid
sequenceDiagram
  participant D as Dispositivo
  participant A as API
  participant R as Redis
  participant M as MongoDB
  participant B as batch_writer

  D->>A: POST /TermoKing|Tunel|Starcool/
  A->>A: Pydantic + progressive_auth
  A->>R: enqueue trama
  A->>M: sync *_dispositivos_MM_YYYY
  A->>M: find_one_and_update comando estado 1→0
  A-->>D: { "comando": "..." }
  R->>B: BRPOP batch
  B->>M: insert_many TK_/TUNEL_/S_{imei}_MM_YYYY
```

---

## 4. Estructura del repositorio

```
ztrack_a/
├── main.py                     # Entry uvicorn (dev)
├── gunicorn.conf.py            # Producción
├── Dockerfile
├── docker-compose.yml          # api, batch, redis, prometheus, grafana
├── docker-compose.mongo.yml    # Override local: MongoDB :27018
├── docker-compose.external.yml # Solo api+batch (Mongo/Redis externos)
├── requirements.txt
├── .env.example
├── recepcion_data.md           # Detalle flujo recepción
├── logica_cerro_prieto.md      # Spec panel Cerro Prieto
├── sistema_a.md                # Este documento
├── app/
│   ├── main.py                 # create_app, lifespan, /health, /metrics
│   ├── core/                   # config, logging, metrics, datetime
│   ├── database/mongodb.py
│   ├── models/                 # termoking, tunel, starcool, common
│   ├── routes/                 # TermoKing, Tunel, Starcool, dashboard, cerro_prieto
│   ├── functions/              # negocio (guardar_datos, queries, decoder…)
│   ├── middleware/auth.py
│   ├── services/redis_service.py
│   ├── workers/batch_writer.py
│   └── static/                 # dashboard + cerro-prieto
├── monitoring/                 # prometheus.yml + Grafana provisioning
├── scripts/install.sh
└── tests/
```

---

## 5. Catálogo de funcionalidades

### 5.1 Sistema base

| Función | Endpoint / componente | Validación |
|---------|----------------------|------------|
| Health check Mongo+Redis+colas | `GET /health` | Smoke OK → `healthy` |
| Métricas Prometheus | `GET /metrics` | Smoke OK |
| Docs Swagger (dev) | `GET /docs` | Smoke OK |
| Redirect raíz → panel | `GET /` → 302 `/dashboard/` | Smoke OK |
| Panel flota estático | `GET /dashboard/` | Smoke OK |
| Panel Cerro Prieto estático | `GET /cerro-prieto/` | Smoke OK |

### 5.2 Ingesta de telemetría (bidireccional)

| Módulo | Endpoint | Colección trama | Validación |
|--------|----------|-----------------|------------|
| TermoKing | `POST /TermoKing/` | `TK_{imei}_{MM}_{YYYY}` | Smoke OK |
| Túnel | `POST /Tunel/` | `TUNEL_{imei}_{MM}_{YYYY}` | Smoke OK |
| Starcool | `POST /Starcool/` | `S_{imei}_{MM}_{YYYY}` | Smoke OK |

**Respuesta actual al dispositivo** (código en `telemetry_ingest.py`):

```json
{ "comando": "sin comandos pendientes" }
```

o, si hay pendiente:

```json
{ "comando": "Trama_Readout(3)" }
```

> Nota: campos `status`, `imei`, `secured`, `received_at` están **comentados** en el código. Los tests unitarios aún esperan esos campos → fallan.

### 5.3 Comandos (pull model)

| Función | Endpoint | Validación |
|---------|----------|------------|
| Encolar comando TK | `POST /TermoKing/comando/` | Smoke OK |
| Encolar comando Túnel | `POST /Tunel/comando/` | Por paridad de código |
| Encolar comando Starcool | `POST /Starcool/comando/` | Por paridad de código |
| Buscar comandos multi-mes | `POST …/comando/buscar/` | OpenAPI presente |
| Despacho en siguiente POST | respuesta `comando` | Smoke OK (`Trama_Readout(3)`, `PANTALLA:NITRO1*`) |

**Estados de comando:** `1` pendiente · `0` despachado · `3` cancelado.

### 5.4 Consultas TermoKing / Túnel

| Función | Rutas principales |
|---------|-------------------|
| Live (parcial IMEI ≥5) | `POST /TermoKing/live/`, `/Tunel/live/` |
| Tramas por IMEI (12 h o rango, multi-mes) | `POST …/imei/` |
| Decodificado OFICIAL | `POST …/decodificado/live/`, `…/decodificado/imei/` |
| Dispositivos periodo / reporte / reporte_global | `POST …/dispositivos/*` |
| Tablas / gráficas | `POST …/ListarTabla[OK]/`, `…/ListarGrafica[OK]/` |
| Última trama / control / defrost | GET varios bajo `/TermoKing/` |
| Jobs legacy | `GET …/procesar_termo_king`, etileno, madurador Miami |

**Validado en smoke:** `live`, `dispositivos/reporte` (con `mes`/`anio`).

### 5.5 Starcool

| Función | Endpoint |
|---------|----------|
| Ingesta | `POST /Starcool/` |
| Comando / buscar | `POST /Starcool/comando/`, `/comando/buscar/` |
| Live / IMEI / tabla | `POST /live/`, `/imei/`, `/ListarTabla/` |
| Dispositivos | `listar/`, `reporte/`, `reporte-global/` |

**Validado en smoke:** ingesta + `dispositivos/reporte/`.

### 5.6 Dashboard de flota

| Función | Endpoint | Validación |
|---------|----------|------------|
| Flota + estados online/wait/offline | `GET /api/dashboard/flota` | Smoke OK |
| Catálogo equipos | `GET/PUT /api/dashboard/equipos…` | GET OK |
| Última trama | `GET …/dispositivo/{imei}/ultima` | Smoke OK |
| Comandos ejecutados | `GET …/dispositivo/{imei}/comandos` | OpenAPI |
| Decodificar trama | `POST /api/dashboard/decodificar` body `{ "trama": {…} }` | Smoke OK |
| Decodificar última | `GET …/dispositivo/{imei}/decodificar` | OpenAPI |

Umbrales de estado (reporte): online ≤1 h · wait ≤24 h · offline >24 h sin `ultimo_dato`.

### 5.7 Cerro Prieto (IMEI `868428044554560`)

Máquina de maduración que entra por **TermoKing**. Panel parsea `rs` (RIPENER / REEFER_QUEST / INYECTOR) y `d02` (CO₂ / O₂ / humedad por zona).

| Función | Endpoint | Validación |
|---------|----------|------------|
| Estado panel | `GET /api/cerro-prieto/estado` | Smoke OK |
| Whitelist acciones | `GET /api/cerro-prieto/acciones` | Smoke OK |
| Enviar comando | `POST /api/cerro-prieto/comando` | Smoke OK → despachado en siguiente POST |
| Objetivos CO₂/O₂ | GET/POST objetivos + aplicar | GET OK |
| Histórico lecturas gas | `GET /api/cerro-prieto/lecturas` | OpenAPI |

**Acciones whitelist (ejemplos):**

| Acción | Comando |
|--------|---------|
| Nitrógeno zona 1/2/3 / apagar | `PANTALLA:NITRO1*` … `NITRO0*` |
| CO₂ zona 1/2/3 / apagar | `PANTALLA:CO2_1*` … `CO2_0*` |
| Compresor 1/2 ON/OFF | `PANTALLA:COMP_1_ON*` … |
| Bypass oxígeno | `PANTALLA:INYECTOR:&O0*` / `&O1*` |
| Madurador ON/OFF | `PANTALLA:MADURADOR_ENCENDER*` / `…_APAGAR*` |

**Bitmap inyector:** leyenda en código `0 = Encendido`, `1 = Apagado`.

### 5.8 Persistencia asíncrona

| Componente | Rol | Validación |
|------------|-----|------------|
| Redis `ztrack:telemetry:queue` | Buffer de tramas | Health queues `main:0` tras ingestas |
| DLQ `ztrack:telemetry:dlq` | Fallos de escritura | Presente en health |
| `batch_writer` | `insert_many` por colección | Contenedor `ztrack_batch` UP; colecciones creadas |
| Fallback | Escritura directa Mongo si Redis cae | Cubierto en tests unitarios (parcial) |

### 5.9 Auth / seguridad

| Mecanismo | Estado |
|-----------|--------|
| `ENABLE_AUTH=false` (default) | Acepta todos (legacy) |
| Header `X-Device-Key` | Progressive auth cuando auth ON |
| CORS `*` | Activo |
| Docs off en production | Por `APP_ENV` |
| `POST /admin/devices/register` | **Documentado en README, no implementado** |

### 5.10 Observabilidad

| Servicio | Puerto host | Validación |
|----------|-------------|------------|
| API | 9050 | healthy |
| Redis | 6380 → 6379 | healthy |
| Mongo (override local) | 27018 → 27017 | healthy |
| Prometheus | 9090 | healthy |
| Grafana | 9200 | healthy (admin / ztrack) |

---

## 6. Modelo de datos MongoDB

### Colecciones por módulo (patrón mensual)

| Tipo | Tramas | Dispositivos | Control |
|------|--------|--------------|---------|
| TermoKing | `TK_{imei}_{MM}_{YYYY}` | `TK_dispositivos_{MM}_{YYYY}` | `TK_control_{MM}_{YYYY}` |
| Túnel | `TUNEL_{imei}_{MM}_{YYYY}` | `TUNEL_dispositivos_*` | `TUNEL_control_*` |
| Starcool | `S_{imei}_{MM}_{YYYY}` | `S_dispositivos_*` | `S_control_*` |

Otras: `{IMEI}_OFICIAL_{año}`, `{IMEI}_TUNEL_OFICIAL_{año}`, catálogo dashboard, panel Cerro Prieto, logs/eventos.

### Observado en la virtualización (2026-11)

Tras smoke tests, Mongo (`ztrack_db`) contenía entre otras:

- `TK_860389053784506_11_2026`, `TK_868428044554560_11_2026`
- `TUNEL_860389053784506_11_2026`, `S_860389053784506_11_2026`
- `TK_dispositivos_11_2026`, `TUNEL_dispositivos_11_2026`, `S_dispositivos_11_2026`
- `TK_control_11_2026`, `TUNEL_control_11_2026`, `S_control_11_2026`

---

## 7. Inventario de endpoints (OpenAPI)

**70 paths** expuestos con `APP_ENV=development` (sin contar estáticos montados).

Grupos:

1. **Sistema:** `/`, `/health`, `/metrics`, `/docs`
2. **TermoKing:** ~25 rutas (ingesta, consultas, jobs legacy)
3. **Tunel:** ~15 rutas
4. **Starcool:** ~10 rutas
5. **Dashboard API:** `/api/dashboard/*`
6. **Cerro Prieto API:** `/api/cerro-prieto/*`
7. **UI estática:** `/dashboard/`, `/cerro-prieto/`

Listado completo disponible en runtime: `http://localhost:9050/openapi.json`.

---

## 8. Virtualización (Docker)

### 8.1 Servicios

| Contenedor | Imagen / build | Puerto host |
|------------|----------------|-------------|
| `ztrack_api` | build Dockerfile | **9050** |
| `ztrack_batch` | mismo build, cmd batch_writer | — |
| `ztrack_redis` | redis:7-alpine | **6380** |
| `ztrack_mongo` | mongo:7 (`docker-compose.mongo.yml`) | **27018** |
| `ztrack_prometheus` | prom/prometheus:v2.52.0 | **9090** |
| `ztrack_grafana` | grafana/grafana:10.4.2 | **9200** |

### 8.2 Cómo levantar (validado en esta auditoría)

```bash
cp .env.example .env
# En .env para la red Docker:
#   MONGO_DETAILS_OK=mongodb://mongo:27017
#   BD_DETAILS_OK=ztrack_db

docker compose -f docker-compose.yml -f docker-compose.mongo.yml up -d --build

curl http://localhost:9050/health
# → {"status":"healthy","components":{"mongodb":"ok","redis":"ok"},"queues":{"main":0,"dlq":0}}
```

**URLs útiles**

| Recurso | URL |
|---------|-----|
| API / health | http://localhost:9050/health |
| Swagger | http://localhost:9050/docs |
| Panel flota | http://localhost:9050/dashboard/ |
| Cerro Prieto | http://localhost:9050/cerro-prieto/ |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:9200 (admin / ztrack) |

**Sin Mongo local:** usar `docker-compose.yml` solo y apuntar `MONGO_DETAILS_OK` a Atlas/host externo; o `docker-compose.external.yml` si Redis también es externo.

### 8.3 Diagrama de despliegue virtualizado

```mermaid
flowchart TB
  subgraph host [Host WSL / Windows]
    H9050[9050]
    H6380[6380]
    H27018[27018]
    H9090[9090]
    H9200[9200]
  end

  subgraph net [Red ztrack_a_default]
    api[ztrack_api]
    batch[ztrack_batch]
    redis[ztrack_redis]
    mongo[ztrack_mongo]
    prom[ztrack_prometheus]
    graf[ztrack_grafana]
  end

  H9050 --> api
  H6380 --> redis
  H27018 --> mongo
  H9090 --> prom
  H9200 --> graf
  api --> redis
  api --> mongo
  batch --> redis
  batch --> mongo
  prom --> api
  graf --> prom
```

---

## 9. Resultados de pruebas

### 9.1 Suite `pytest` (venv Python 3.12)

```text
83 tests collected
63 PASSED
20 FAILED
```

| Archivo | Resultado aproximado | Hallazgos |
|---------|----------------------|-----------|
| `test_trama_decoder.py` | PASS | Decodificador 1B02 OK |
| `test_dashboard_equipos.py` | PASS | Normalización catálogo OK |
| `test_mes_anio.py` | PASS | Zona America/Lima OK |
| `test_cerro_prieto.py` | Mayoría PASS; 2 FAIL | Bitmap inyector: tests esperan semántica invertida vs leyenda código (`0=Encendido`) |
| `test_endpoints.py` | Varios FAIL | `/` ahora 302; respuesta ingest solo `comando`; mocks de rutas consulta incompletos; `estado` fuera de rango no rechaza |
| `test_models.py` | Varios FAIL | Fecha `$date`/ISO no se coerce a `datetime`; falta `is_strict_imei` / `clock_drift_seconds`; `estado=None` no default 1 |
| `test_guardar_datos.py` | 1 FAIL | Doble llamada `find_one_and_update` vs expectativa `once` |

**Interpretación:** el producto en Docker **funciona** para el flujo crítico; la suite está **desactualizada** respecto al código actual (respuesta mínima al dispositivo, redirect del root, parsers/schemas simplificados).

### 9.2 Smoke tests contra stack Docker

| Resultado | Caso |
|-----------|------|
| PASS | `GET /health` healthy |
| PASS | `GET /metrics` |
| PASS | `GET /` → 302 dashboard |
| PASS | `GET /dashboard/`, `/cerro-prieto/`, `/docs` |
| PASS | `POST /TermoKing/`, `/Tunel/`, `/Starcool/` |
| PASS | `POST /TermoKing/comando/` + despacho en siguiente POST |
| PASS | `POST /TermoKing/live/` |
| PASS | `GET /api/dashboard/flota`, `/equipos`, `…/ultima` |
| PASS | `POST /api/dashboard/decodificar` con `{ "trama": {…} }` |
| PASS | Ingesta Cerro Prieto + `/estado` + `/acciones` + `/comando` + despacho `PANTALLA:NITRO1*` |
| PASS | `GET /api/cerro-prieto/objetivos` |
| PASS | `POST /Starcool/dispositivos/reporte/` |
| PASS | `POST /TermoKing/dispositivos/reporte/` con `{mes, anio}` |
| PASS | 404 ruta inexistente |
| PASS | Prometheus :9090, Grafana :9200 |

**Cobertura funcional smoke:** ~26 casos críticos del sistema en vivo — **todos OK** con payloads correctos.

### 9.3 Ejemplo real validado (comando bidireccional)

```bash
# 1) Encolar
curl -X POST http://localhost:9050/TermoKing/comando/ \
  -H 'Content-Type: application/json' \
  -d '{"imei":"860389053784506","comando":"Trama_Readout(3)"}'

# 2) Dispositivo reporta → recibe comando
curl -X POST http://localhost:9050/TermoKing/ \
  -H 'Content-Type: application/json' \
  -d '{"i":"860389053784506","estado":1}'
# → {"comando":"Trama_Readout(3)"}
```

---

## 10. Variables de entorno clave

| Variable | Rol | Default típico |
|----------|-----|----------------|
| `MONGO_DETAILS_OK` | URI Mongo | `mongodb://mongo:27017` (Docker) |
| `BD_DETAILS_OK` | Nombre DB | `ztrack_db` |
| `REDIS_HOST` / `PORT` | Redis | `redis` / `6379` en Compose |
| `APP_ENV` | development → docs+reload+batch in-process | `development` |
| `APP_PORT` | Puerto API | `9050` |
| `APP_TIMEZONE` | Fechas de negocio | `America/Lima` |
| `ENABLE_AUTH` | Auth progresiva | `false` |
| `BATCH_SIZE` / `BATCH_TIMEOUT_SECONDS` | Writer | `50` / `2.0` |
| `GRAFANA_ADMIN_*` | Login Grafana | `admin` / `ztrack` |

---

## 11. Hallazgos y gaps

| ID | Hallazgo | Severidad |
|----|----------|-----------|
| G1 | Tests desalineados con respuesta mínima `{comando}` y redirect `/` | Media (calidad CI) |
| G2 | Schemas no implementan coerciones que los tests asumen (`fecha`, `estado`, `clock_drift`, `is_strict_imei`) | Media |
| G3 | `POST /admin/devices/register` documentado en README pero **ausente** | Baja/Media |
| G4 | Semántica bitmap inyector: código `0=ON`; 2 tests esperan lo contrario | Baja (docs/tests) |
| G5 | `docker-compose.yml` asume Mongo externo; se añadió `docker-compose.mongo.yml` para virtualización local completa | Info |
| G6 | Jobs legacy GET (etileno, madurador, procesar_termo_king) no cubiertos por smoke en esta auditoría | Info |

---

## 12. Cómo operar / probar de nuevo

```bash
# Virtualizar
docker compose -f docker-compose.yml -f docker-compose.mongo.yml up -d --build

# Tests unitarios (sin Docker)
source .venv/bin/activate   # o: uv venv --python 3.12 && uv pip install -r requirements.txt
pytest tests/ -v

# Smoke rápido
curl -s http://localhost:9050/health
curl -s -X POST http://localhost:9050/TermoKing/ \
  -H 'Content-Type: application/json' \
  -d '{"i":"860389053784506","estado":1}'
```

---

## 13. Conclusión de validación

El sistema **ZTRACK A** está virtualizado y operativo en Docker con las funcionalidades centrales **validadas en vivo**:

1. Ingesta tri-módulo (TermoKing / Túnel / Starcool)  
2. Cola Redis + batch writer → MongoDB  
3. Comandos bidireccionales (API y Cerro Prieto)  
4. Paneles web y APIs de flota / Cerro Prieto  
5. Observabilidad Prometheus + Grafana  

La suite automatizada refleja deuda técnica (20 fallos por expectativas antiguas), no un fallo del stack Docker en el flujo principal. Prioridad recomendada: alinear tests con el contrato real de respuesta al dispositivo y con los schemas actuales.

---

*Generado a partir de exploración de código, `pytest` (83 tests) y smoke tests contra contenedores `ztrack_*` el 2026-11-27.*

---

## 14. Unificación apiztrackok → dual-port (9050 + 9051)

### Matriz de responsabilidades

| Puerto | Contenedor | Rol |
|--------|------------|-----|
| **9050** | `ztrack_a_api` | Ingesta Redis→Mongo, dashboard, Cerro Prieto, `/health`, `/metrics` |
| **9051** | `ztrack_a_apiok` | HTTP apiok (consultas, UI `/jobs/`, encola jobs) — **no ejecuta** Procesar_Trama en el request |
| — | `ztrack_a_apiok_worker_decode` | Jobs decode TK/Túnel/Starcool (fuera de HTTP :9051) |
| — | `ztrack_a_apiok_worker_biz` | Jobs Driscoll / ProyectoDR / Madurador |
| — | `ztrack_a_batch` + `ztrack_a_redis` | Persistencia asíncrona de tramas crudas (único batch; API sin batch embebido) |

**Misma Mongo:** `MONGO_DETAILS_OK` + `BD_DETAILS_OK` compartidos.

### Alimentación unificada

- Dispositivos → **solo** `POST :9050/TermoKing|Tunel|Starcool/`
- En `:9051`, `POST /TermoKing/`, `/Tunel/`, `/Datos/` responden **410 Gone**

### Jobs serial (sustituye el terminal/venv)

Endpoints pesados en `:9051` encolan trabajo durable (`processor_jobs` / `processor_job_events`):

- Default: responde `{job_id, status: accepted}` (sobrevive desconexión del cliente)
- `?wait=1`: espera el resultado (compatibilidad cron)
- `?limite=N` en decode TK/Túnel (default 500)

Monitor UI: http://localhost:9051/jobs/ · API `GET http://localhost:9051/api/jobs/list`  
(`:9050/jobs/` solo redirige a `:9051`.)

### Levantar stack unificado

```bash
docker compose -f docker-compose.yml -f docker-compose.mongo.yml up -d --build
curl http://localhost:9050/health
curl http://localhost:9051/health
curl 'http://localhost:9051/TermoKing/procesar_termo_king?limite=1'
```

Archivos clave: `apiok/`, `Dockerfile.apiok`, `requirements.apiok.txt`, servicio `apiok` en `docker-compose.yml`.

---

## 15. Capacidad ~300 telemetrías — optimización y anti-cuelgue

### Proyección de carga

| Cadencia por IMEI | Tramas/min (300) | Riesgo principal |
|------------------|------------------:|------------------|
| 5 min | ~60 | Bajo en :9050 |
| 2 min | ~150 | Sync Mongo si no hay throttle |
| 1 min | ~300 | Jobs :9051 + cola Redis |

### Optimizaciones aplicadas

| Área | Cambio |
|------|--------|
| Ingesta | `DEVICE_SYNC_TTL_SECONDS=45` — no hace update de dispositivos en cada trama |
| Batch | `BATCH_SIZE=100` + heartbeat Redis para healthcheck |
| Procesar_Trama | `await` en writes; límite cold-start; respuesta slim; prints off |
| Driscoll / ProyectoDR | límite default **500** (antes 10k / 1k) |
| Jobs :9051 | timeout 300s + heartbeat; status `timeout`/`stalled` |
| Docker | `mem_limit`/`cpus` en api/apiok/batch/redis; Redis `maxmemory 256mb` |
| Gunicorn | workers acotados (2–4), no `2×CPU+1` ciego |

### Anti-cuelgue y reinicio (independencia 9050 / 9051)

**Causa típica del cuelgue de :9051:**  
1) Doble batch (`api` en `development` + contenedor `batch`) saturando Mongo/CPU.  
2) Jobs pesados (`Procesar_Trama`, Driscoll…) en el mismo process/event-loop que uvicorn :9051.

**Mitigación actual:**

1. `RUN_EMBEDDED_BATCH=false` en el servicio `api` → solo `ztrack_batch` escribe Redis→Mongo.
2. `APIOK_EXTERNAL_WORKER=1` → HTTP :9051 solo encola; `apiok_worker_decode` + `apiok_worker_biz` ejecutan.
3. Contenedores con `restart: unless-stopped` + healthchecks.
4. Watchdog: [`scripts/watchdog_ztrack.sh`](scripts/watchdog_ztrack.sh)

```bash
docker compose -f docker-compose.yml -f docker-compose.mongo.yml up -d --build
# Debe verse: api, apiok, apiok_worker_decode, apiok_worker_biz, batch, redis, …

*/2 * * * * /path/to/ztrack_a/scripts/watchdog_ztrack.sh >> /tmp/ztrack_watchdog.log 2>&1
```

5. Monitor jobs: http://localhost:9051/jobs/

### Variables clave (.env)

```bash
DEVICE_SYNC_TTL_SECONDS=45
BATCH_SIZE=100
GUNICORN_WORKERS=2
APIOK_JOB_TIMEOUT_SECONDS=300
APIOK_JOB_STALE_SECONDS=600
APIOK_VERBOSE_PRINTS=0
ZTRACK_REDIS_QUEUE_WARN=1000
```
