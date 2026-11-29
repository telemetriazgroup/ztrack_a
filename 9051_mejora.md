# Mejora de `:9051` — robustez, completitud y escalabilidad

**Proyecto:** `ztrack_a`  
**Fecha:** 2026-11-29  
**Ámbito:** servicio `apiok` en `:9051`, consumo desde `z_temp`, jobs pesados y consultas generales/detalle.

---

## 1. Objetivo

Llevar el puerto `:9051` al siguiente nivel para que:

1. Sirva consultas generales rápidas y completas para `z_temp`.
2. Mantenga endpoints de detalle e histórico sin obligar al frontend a consultarlos masivamente.
3. No se bloquee cuando corran procesos pesados como:
   - `Procesar_Trama`
   - `PreTermoking`
   - `procesar_driscoll_tunel`
   - `procesar_proyecto_dr`
   - jobs de Madurador
4. Escale de ~300 telemetrías actuales a ~1000 sin degradación severa.

La meta operativa es separar claramente:

- **ingesta** en `:9050`
- **lectura/API** en `:9051`
- **procesamiento pesado** en workers separados
- **histórico** para consultas puntuales
- **snapshot general** para consumo frecuente

---

## 2. Estado actual

### 2.1 Distribución actual

- `:9050` recibe tramas de dispositivos:
  - `POST /TermoKing/`
  - `POST /Tunel/`
  - `POST /Starcool/`
- `:9051` expone consultas, UI de jobs y procesos legacy heredados de `apiok`.

Actualmente `:9051` ya fue aislado parcialmente para no colgarse:

- `RUN_EMBEDDED_BATCH=false`
- `APIOK_EXTERNAL_WORKER=1`
- `apiok_worker` separado para jobs pesados

Esto evita que el HTTP de `:9051` se quede ocupado ejecutando decode o jobs largos dentro del mismo proceso web.

---

## 3. Endpoints clave de `:9051`

## 3.1 TermoKing

- General:
  - `http://161.132.53.51:9051/TermoKing/ultimo_estado_dispositivos/`
- Detalle histórico:
  - `http://161.132.53.51:9051/TermoKing/buscar_datos_oficiales/{imei}`
- Detalle puntual:
  - `http://161.132.53.51:9051/TermoKing/ConsultarUltimaTrama/{imei}`

## 3.2 Túnel

- General:
  - `http://161.132.53.51:9051/Tunel/ultimo_estado_dispositivos/`
- Detalle histórico:
  - `http://161.132.53.51:9051/Tunel/buscar_datos_oficiales/{imei}`

## 3.3 Starcool / Starcool2 en `:9051`

- General:
  - `http://161.132.53.51:9051/Starcool/ultimo_estado_dispositivos/`
- Alias general usado por `z_temp`:
  - `http://161.132.53.51:9051/Starcool/dispositivos/`
- Detalle puntual:
  - `http://161.132.53.51:9051/Starcool/ultimo_dato/{imei}`
- Detalle histórico:
  - `http://161.132.53.51:9051/Starcool/buscar_datos_oficiales/{imei}`

---

## 4. Qué consume hoy `z_temp`

La capa de `z_temp` separa los orígenes así:

- Túnel + TermoKing + Starcool2 desde `161.132.53.51:9051`
- Starcool legacy desde `161.132.206.104:9112`

En la práctica, para `:9051`, el consumo frecuente se hace sobre endpoints generales tipo:

- `/TermoKing/ultimo_estado_dispositivos/`
- `/Tunel/ultimo_estado_dispositivos/`
- `/Starcool/dispositivos/`

Esto implica que los endpoints generales deben venir lo más completos posible, porque si `z_temp` tiene que completar información con llamadas de detalle por IMEI, el costo total del sistema se multiplica.

---

## 5. Hallazgos medidos en producción

Se validó tiempo aproximado de respuesta en producción:

| Endpoint | Tiempo aprox. | Equipos |
|----------|---------------:|--------:|
| `TermoKing/ultimo_estado_dispositivos/` | ~264 ms | 63 |
| `Tunel/ultimo_estado_dispositivos/` | ~314 ms | 80 |
| `Starcool/dispositivos/` | ~11.9 s | 145 |

### Conclusión inmediata

El problema principal de lentitud en `:9051` no está distribuido de forma uniforme.  
El caso más crítico es **Starcool en 9051**, cuyo general tarda casi 12 segundos, mientras Túnel y TermoKing permanecen en el rango de cientos de milisegundos.

---

## 6. Comparación: endpoint general vs endpoint detalle

## 6.1 Forma actual del endpoint general

Los tres generales exponen por dispositivo algo como:

- `imei`
- `estado_conexion`
- `ultima_actualizacion`
- `minutos_desde_ultimo_dato`
- `power_state_texto`
- `en_rango`
- `en_defrost`
- `ultimo_dato` con un subconjunto de campos

## 6.2 Problema funcional

El endpoint general **no trae todos los datos que ya existen en el detalle**.

Eso obliga a una de estas dos cosas:

1. el frontend vive con información incompleta, o
2. hace llamadas adicionales por IMEI para completar campos

La opción 2 es la más peligrosa, porque cuando el número de equipos sube, el general deja de ser una sola consulta y se convierte en una tormenta de requests.

## 6.3 Qué falta en el general

En Starcool y Túnel, el detalle expone muchos más campos que el general actual, por ejemplo:

- `ambient_air`
- `relative_humidity`
- `battery_voltage`
- `line_voltage`
- `line_frequency`
- `consumption_ph_1`, `consumption_ph_2`, `consumption_ph_3`
- `condenser_speed`
- `humidity_control`
- `fresh_air_ex_mode`, `fresh_air_ex_rate`, `fresh_air_ex_delay`
- `stateProcess`
- `ethylene`
- `alarm_present` y alarmas derivadas
- `modelo`
- `codigo_unidad`

En cambio, el general hoy reduce el payload a un subconjunto.

### Conclusión funcional

El endpoint general debe convertirse en una **vista suficientemente completa** para el dashboard y para `z_temp`, dejando el detalle casi solo para:

- consultas históricas
- auditoría
- fallback cuando no hay telemetría reciente

---

## 7. Qué hace diferente a Starcool

## 7.1 Diferencia clave en código

TermoKing y Túnel hacen un patrón relativamente simple: recorren la colección de proceso y buscan el último documento oficial ordenando por `_id`.

Starcool hace esto:

1. recorre la colección de control `dispositivos_STARCOOL_OFICIAL_OK`
2. por cada IMEI, abre su colección oficial anual
3. consulta el último documento ordenando por `created_at`
4. si no encuentra, hace una búsqueda adicional por `hasta`

Eso genera un patrón **N+1 queries** por request.

## 7.2 Costos asociados

Para ~145 equipos, el endpoint general de Starcool hace:

- 1 query inicial de control
- hasta 145 búsquedas del último dato
- búsquedas extra de fallback en algunos casos

Además, ordenar por `created_at` puede ser más costoso que ordenar por `_id` si el índice no está optimizado por colección.

## 7.3 Hallazgo importante

Durante el procesamiento Starcool ya se guarda un snapshot en la colección de control con campos como:

- `hasta`
- `ultimo_id`
- `ultimo_dato`
- `procesados_acumulado`
- `actualizado`

Es decir: **ya existe un resumen precalculado**, pero el general no lo reutiliza de forma directa y vuelve a consultar colección por colección.

### Conclusión técnica

El primer salto de performance en Starcool no requiere rediseñar todo: basta con **reusar el snapshot ya guardado** en vez de recalcular o volver a buscar el último oficial por cada IMEI.

---

## 8. Riesgo operativo actual

Estos cron/procesos pueden competir con la API si se ejecutan en el mismo proceso HTTP o si consumen demasiados recursos compartidos:

```bash
*/2 * * * * curl http://161.132.53.51:9051/TermoKing/procesar_termo_king
*/2 * * * * curl http://161.132.53.57:9051/TermoKing/PreTermoking/
*/2 * * * * curl http://161.132.53.51:9051/Tunel/procesar_termo_king
*/2 * * * * curl http://161.132.53.51:9051/Tunel/PreTermoking/

* * * * * curl http://161.132.53.51:9051/Madurador/PreTermoking_tk/
* * * * * curl http://161.132.53.51:9051/Madurador/PreTermoking/

* * * * * curl http://161.132.53.51:9051/TermoKing/procesar_driscoll_tunel/?limite=10
* * * * * curl http://161.132.53.51:9051/TermoKing/procesar_proyecto_dr/?limite=100
```

### Riesgo real

Sí existe peligro de bloqueo si:

- los jobs corren dentro del mismo proceso que atiende HTTP
- compiten por CPU/Mongo con los endpoints generales
- el sistema necesita recorrer mucho histórico mientras responde consultas live

Aunque el aislamiento actual ya mejoró esto en `ztrack_a`, el diseño legacy sigue siendo sensible a crecimiento.

---

## 9. Principios del siguiente nivel

Para escalar correctamente, `:9051` debe basarse en estos principios:

1. **El endpoint general no recalcula**: lee una vista materializada o snapshot.
2. **El detalle no se usa masivamente**: solo histórico, auditoría o fallback.
3. **Los jobs pesados no corren dentro del HTTP**.
4. **Cada dominio pesado tiene su propio carril**:
   - decode TermoKing
   - decode Túnel
   - Starcool
   - Madurador
   - Driscoll
   - ProyectoDR
5. **El dashboard general no toca colecciones históricas si no es necesario**.
6. **La operación debe ser visible y controlable** desde una interfaz de salud, no solo desde logs o cron.

---

## 10. Fases de mejora

## Fase 1 — Ganancia rápida en `:9051`

### Objetivo

Quitar el cuello de botella más evidente sin cambiar todavía toda la arquitectura.

### Estado

**Iniciada.** Ya quedó implementado el primer tramo sobre Starcool en `ztrack_a`:

- el general de Starcool en `:9051` prioriza snapshot persistido
- se reduce la dependencia de `find_one` por IMEI como camino principal
- se añadió `view=compact|full` para el endpoint general de Starcool
- el procesamiento nuevo guarda un `ultimo_dato` más rico para acelerar lecturas futuras

**Avance adicional aplicado:** también quedaron homologados `TermoKing` y `Tunel` con el mismo contrato:

- `GET /TermoKing/ultimo_estado_dispositivos/?view=compact|full`
- `GET /Tunel/ultimo_estado_dispositivos/?view=compact|full`
- `GET /Starcool/dispositivos/?view=compact|full`
- `GET /Starcool/ultimo_estado_dispositivos/?view=compact|full`

### Cambios

1. **Starcool general debe leer del snapshot ya existente**
   - usar `ultimo_dato` y `hasta` guardados en `dispositivos_STARCOOL_OFICIAL_OK`
   - evitar `find_one` por IMEI en cada request general

2. **Ampliar el payload general**
   - incluir en `ultimo_dato` los mismos campos relevantes del detalle reciente
   - evitar que `z_temp` tenga que consultar detalle por cada equipo

3. **Normalizar el shape entre módulos**
   - TermoKing, Túnel y Starcool deben devolver el mismo esquema base
   - idealmente con opción `compact` o `full`

4. **Preparar el panel operativo inicial**
   - vista simple de jobs activos, jobs en error y latencias por endpoint
   - estado de `apiok`, `apiok_worker`, `batch`, Redis y Mongo
   - primera acción manual: relanzar job fallido o marcarlo como cancelado

### Resultado esperado

- bajar Starcool general de segundos a una latencia cercana a los otros generales
- reducir llamadas secundarias desde `z_temp`
- mejorar UX de flota sin tocar histórico

### Pendiente inmediato dentro de la fase 1

- homologar qué campos son obligatorios en `ultimo_dato`
- medir nuevamente en producción Starcool `:9051` después de que el snapshot enriquecido se refresque con nuevas rondas de procesamiento
- decidir si `view=full` será el default productivo de `z_temp` para los tres orígenes

---

## Fase 2 — Snapshot único por origen

### Objetivo

Separar definitivamente “último estado” de “histórico”.

### Estado

**Avanzada en los tres orígenes.** En `ztrack_a` ya quedó preparado el soporte para:

- colección dedicada `fleet_latest_starcool`
- colección dedicada `fleet_latest_termoking`
- colección dedicada `fleet_latest_tunel`
- lectura prioritaria del general desde snapshot dedicado
- fallback temporal a proceso/oficial/control mientras el snapshot nuevo se puebla
- upsert del snapshot en `Procesar_Trama` de TermoKing y Túnel, y en el procesamiento Starcool

Esto permite una transición segura sin romper compatibilidad con datos previos.

### Cambios

Crear colecciones snapshot dedicadas:

- `fleet_latest_termoking`
- `fleet_latest_tunel`
- `fleet_latest_starcool`

Cada vez que se procesa una trama válida:

- se actualiza histórico oficial
- se actualiza snapshot del equipo
- se actualiza un resumen operativo consumible por panel de salud

El endpoint general consulta solo la snapshot, por ejemplo:

- `find({"estado":1}).sort("imei", 1)`

### Ventajas

- una sola colección por general
- índices simples
- menos lectura cruzada en colecciones mensuales/anuales
- menor variabilidad de latencia

### Pendiente inmediato dentro de la fase 2

- poblar las colecciones `fleet_latest_*` con más ciclos reales de procesamiento
- índices `imei` unique + `estado+imei` se crean al arranque de apiok/worker (`GET /api/ops/indexes`)
- medir latencia en producción tras el refresh de snapshots
- fase 3 de panel `/ops/` validada en local; falta workers por dominio en prod

### Interfaz operativa esperada

En esta fase ya debe existir un panel `/ops/` o `/jobs/ops/` con:

- salud por servicio
- colas pendientes por dominio
- jobs en `running`, `accepted`, `timeout`, `stalled`, `error`
- latencia reciente de:
  - `TermoKing/ultimo_estado_dispositivos/`
  - `Tunel/ultimo_estado_dispositivos/`
  - `Starcool/dispositivos/`
- edad del último dato por origen
- estado de watchdog y último reinicio automático

---

## Fase 3 — Separación total de jobs y API

### Objetivo

Eliminar el riesgo de que un decode o proceso masivo bloquee el HTTP.

### Estado

**Validada en local (ztrack_a).** Panel operativo de `:9051` disponible y smoke OK:

- UI: `http://localhost:9051/ops/`
- API: `http://localhost:9051/api/ops/summary` → `status=healthy`
- acciones verificadas:
  - cancelar / reencolar jobs
  - marcar stale
  - pausar / reanudar dominio (`ops_domain_control`; claim con `$nin` paused)
  - probe de latencia de generales (`ops_latency_samples`)
  - solicitar reinicio de `apiok_worker` (con `OPS_ALLOW_DOCKER_RESTART=1` + docker.sock)
- probe local post-fix: TK ~3 ms · Túnel ~2 ms · Starcool ~2 ms (compact/snapshot)
- colecciones: `ops_domain_control`, `ops_restart_requests`, `ops_latency_samples`
- workers externos por dominio + `RUN_EMBEDDED_BATCH=false` / `APIOK_EXTERNAL_WORKER=1`
  - `ztrack_a_apiok_worker_decode` → TK/Túnel/Starcool decode+pre
  - `ztrack_a_apiok_worker_biz` → Driscoll / ProyectoDR / Madurador

### Heartbeat / índices (cierre local)

- `POST /api/ops/heartbeat` — watchdog y workers escriben `ops_heartbeats`
- panel `/ops/` muestra age del heartbeat y último `ops_restart_requests`
- índices al startup: `fleet_latest_*`, jobs, ops_*
- watchdog marca stale vía HTTP y reporta ciclo OK al panel

### Workers por dominio

- env `APIOK_WORKER_DOMAINS` (CSV) + `APIOK_WORKER_NAME` + `APIOK_WORKER_CONCURRENCY`
- claim filtra por dominio y respeta pause; `claimed_by` identifica el worker
- `/ops` reinicia ambos contenedores (`OPS_APIOK_WORKER_CONTAINERS`)

### Pendiente (fase 3 completa / prod)

1. Deploy a producción y medición real bajo carga.
2. (opcional) más granularidad: un worker por origen decode si la flota crece.

### Cambios

1. Cron/pesados encolan jobs; HTTP no ejecuta decode embebido cuando el worker externo está activo.
2. Workers separados por dominio (local):
   - `apiok_worker_decode` (termoking/tunel/starcool)
   - `apiok_worker_biz` (driscoll/proyecto_dr/madurador)
3. Límites de concurrencia por worker (`APIOK_WORKER_*_CONCURRENCY`).
4. Reintentos controlados.
5. Timeouts y heartbeat por job.
6. Acciones seguras desde interfaz:
   - reiniciar worker
   - reencolar job
   - cancelar job colgado
   - marcar job stale
   - pausar temporalmente un dominio pesado

### Resultado esperado

- el HTTP queda liviano
- los jobs siguen avanzando aunque el cliente cierre conexión
- el watchdog puede reiniciar workers sin afectar la API de lectura
- operación guiada sin entrar al servidor a revisar procesos manualmente

---

## Fase 4 — Escalado a 1000 telemetrías

### Objetivo

Sostener crecimiento sin rediseños de emergencia.

### Acciones

1. **Índices**
   - snapshot por `imei`
   - histórico por `imei + fecha` o `created_at`
   - proceso/control por `estado`, `periodo`, `imei`

2. **Presupuesto de latencia**
   - general: `< 300 ms`
   - detalle puntual: `< 500 ms`
   - histórico 12h: `< 2 s`
   - jobs: asíncronos

3. **Rate limiting lógico**
   - limitar detalle histórico de alto costo
   - cache breve para listados generales si se requiere

4. **Observabilidad**
   - medir duración por endpoint
   - medir duración por job
   - medir cola y jobs pendientes
   - alertar por latencia y backlog

5. **Partición operativa**
   - un pool de workers para decode
   - otro para procesos de negocio (Madurador/Driscoll/ProyectoDR)
   - evitar que un dominio hambriento consuma todos los slots

6. **Consola de operación**
   - ver salud global del sistema
   - ver procesos activos en tiempo real
   - reiniciar workers bloqueados
   - cortar un job que excedió ventana operacional
   - habilitar/deshabilitar temporalmente cron pesados por dominio

---

## 10.1 Interfaz de control y salud del sistema

Además de las optimizaciones de backend, el sistema debe tener una interfaz operativa dedicada.

### Objetivo

Que el equipo pueda saber en segundos:

- si `:9051` está sano
- si los workers están vivos
- si hay jobs atascados
- cuál origen está degradando el sistema
- si hace falta reiniciar un worker o cancelar un job

### Vista recomendada

Un panel interno, por ejemplo:

- `http://<host>:9051/ops/`

o como extensión de:

- `http://<host>:9051/jobs/`

### Módulos del panel

1. **Salud general**
   - estado de `apiok`
   - estado de workers
   - estado de Redis
   - estado de Mongo
   - heartbeat del batch
   - timestamp del último ciclo correcto por dominio

2. **Estado de colas y jobs**
   - jobs `accepted`
   - jobs `running`
   - jobs `done`
   - jobs `error`
   - jobs `timeout`
   - jobs `stalled`
   - duración de ejecución
   - tiempo en cola

3. **Latencias de endpoints**
   - promedio y p95 de generales
   - promedio y p95 de detalle
   - endpoint más lento del momento
   - tendencia de los últimos minutos

4. **Control operativo**
   - reiniciar worker de dominio
   - relanzar job
   - cancelar job
   - marcar stale y liberar
   - pausar dominio pesado
   - reanudar dominio pesado

5. **Alertas visibles**
   - `Starcool/dispositivos/ > X ms`
   - backlog de jobs por encima de umbral
   - worker sin heartbeat
   - watchdog reiniciando repetidamente
   - ausencia de telemetría reciente por origen

### Regla de seguridad

La interfaz no debe matar procesos arbitrariamente dentro del host.  
Debe actuar sobre:

- jobs persistidos
- flags de pausa por dominio
- restart controlado de contenedores/workers definidos

Es decir, reinicio seguro y observable, no acciones destructivas ciegas.

### Beneficio

Esta interfaz convierte el sistema de “hay que entrar al servidor a revisar” en un sistema operable por panel:

- diagnóstico rápido
- menor MTTR
- menos dependencia de inspección manual por terminal
- más confianza al subir carga y número de equipos

---

## 11. Estrategia de completitud de datos

La regla recomendada es:

### General

Debe devolver:

- salud/conectividad
- resumen
- último dato suficientemente completo para tablero, flota, alertas y análisis de operación

### Detalle

Debe quedar para:

- histórico 12h o rango
- series para gráficas
- auditoría o soporte
- fallback cuando el general no tiene dato fresco

### Recomendación de contrato

Adoptar uno de estos dos modelos:

1. `GET /.../ultimo_estado_dispositivos/?view=compact`
2. `GET /.../ultimo_estado_dispositivos/?view=full`

O bien:

- dejar por defecto el payload completo
- y ofrecer otro endpoint liviano si en el futuro hace falta

Para `z_temp`, lo importante es que el general sea suficiente y estable.

---

## 12. Qué se debe optimizar primero

Orden recomendado de ejecución:

1. Optimizar Starcool general para usar snapshot ya persistido.
2. Homologar payload general vs detalle reciente.
3. Crear snapshot única por origen.
4. Mover cron pesados a cola + workers especializados.
5. Medir y ajustar índices para histórico y snapshots.
6. Construir panel de salud y control operativo.

---

## 12.1 Simulación de consumo antes de producción

Esta sección muestra cómo se espera que consuma `z_temp` los endpoints una vez aplicadas las mejoras de fase 1 y fase 2 en `:9051`.

## Caso A — consumo general normal de flota

### 1. TermoKing general

Request:

```http
GET http://161.132.53.51:9051/TermoKing/ultimo_estado_dispositivos/?view=full
```

Respuesta esperada:

```json
{
  "data": {
    "resumen": {
      "total_dispositivos": 63,
      "online": 54,
      "wait": 6,
      "offline": 3,
      "en_defrost": 8,
      "power_on": 55,
      "power_off": 8,
      "zona_horaria": "GMT-5"
    },
    "dispositivos": [
      {
        "imei": "868428041343744",
        "estado_conexion": "online",
        "ultima_actualizacion": "2026-11-29T09:08:12",
        "minutos_desde_ultimo_dato": 1.2,
        "power_state_texto": "on",
        "en_rango": true,
        "en_defrost": false,
        "ultimo_dato": {
          "set_point": -18.0,
          "temp_supply_1": -17.6,
          "return_air": -18.1,
          "ambient_air": 29.3,
          "relative_humidity": 84.2,
          "co2_reading": 0.3,
          "o2_reading": 20.8,
          "power_state": 1,
          "line_voltage": 460,
          "line_frequency": 60,
          "battery_voltage": 12.8,
          "numero_alarma": 0,
          "capacity_load": 74.0,
          "telemetria_id": 185533,
          "created_at": "2026-11-29T09:08:12"
        }
      }
    ]
  },
  "code": 200,
  "message": "Ultimo estado por dispositivo recuperado correctamente."
}
```

### 2. Túnel general

Request:

```http
GET http://161.132.53.51:9051/Tunel/ultimo_estado_dispositivos/?view=full
```

Respuesta esperada:

```json
{
  "data": {
    "resumen": {
      "total_dispositivos": 80,
      "online": 70,
      "wait": 7,
      "offline": 3,
      "en_defrost": 10,
      "power_on": 72,
      "power_off": 8,
      "zona_horaria": "GMT-5"
    },
    "dispositivos": [
      {
        "imei": "868428042964407",
        "estado_conexion": "online",
        "ultima_actualizacion": "2026-11-29T09:07:51",
        "minutos_desde_ultimo_dato": 1.5,
        "power_state_texto": "on",
        "en_rango": true,
        "en_defrost": false,
        "ultimo_dato": {
          "set_point": -20.0,
          "temp_supply_1": -19.4,
          "return_air": -19.8,
          "ambient_air": 28.1,
          "relative_humidity": 78.0,
          "co2_reading": 0.2,
          "power_state": 1,
          "line_voltage": 458,
          "line_frequency": 60,
          "alarm_present": 0,
          "alarma_01": 0,
          "alarma_02": 0,
          "telemetria_id": 92341,
          "fecha": "2026-11-29T09:07:51",
          "created_at": "2026-11-29T09:07:51"
        }
      }
    ]
  },
  "code": 200,
  "message": "Ultimo estado por dispositivo recuperado correctamente."
}
```

### 3. Starcool general

Request:

```http
GET http://161.132.53.51:9051/Starcool/dispositivos/?view=full
```

Respuesta esperada:

```json
{
  "data": {
    "resumen": {
      "total_dispositivos": 145,
      "online": 126,
      "wait": 14,
      "offline": 5,
      "en_defrost": 12,
      "power_on": 128,
      "power_off": 17,
      "zona_horaria": "GMT-5"
    },
    "dispositivos": [
      {
        "imei": "860389050564851",
        "estado_conexion": "online",
        "ultima_actualizacion": "2026-11-29T09:08:44",
        "minutos_desde_ultimo_dato": 0.8,
        "power_state_texto": "on",
        "en_rango": true,
        "en_defrost": false,
        "ultimo_dato": {
          "id": 251812,
          "imei": "860389050564851",
          "codigo_unidad": "ZGRU5648510",
          "modelo": "STARCOOL",
          "set_point": -17.5,
          "temp_supply_1": -17.2,
          "return_air": -17.8,
          "ambient_air": 27.6,
          "relative_humidity": 81.1,
          "co2_reading": 0.4,
          "o2_reading": 20.9,
          "line_voltage": 460,
          "line_frequency": 60,
          "battery_voltage": 12.7,
          "power_state": 1,
          "humidity_control": 1,
          "humidity_set_point": 85.0,
          "set_point_o2": 21.0,
          "set_point_co2": 0.5,
          "capacity_load": 68.0,
          "alarm_present": 0,
          "numero_alarma": 0,
          "telemetria_id": 55128,
          "created_at": "2026-11-29T09:08:44"
        }
      }
    ]
  },
  "code": 200,
  "message": "Lista de dispositivos StarCool recuperada correctamente."
}
```

### Qué gana `z_temp` con esto

Con este contrato, `z_temp` puede:

- llenar la flota con una sola llamada por origen
- mostrar estado, sensores y señales principales sin pedir detalle por cada IMEI
- usar el detalle solo para histórico o fallback

---

## Caso B — consulta detalle solo cuando hace falta

### Regla recomendada en `z_temp`

1. Consumir siempre primero el endpoint general `view=full`.
2. Solo consultar detalle si:
   - `estado_conexion == "offline"`
   - `ultima_actualizacion` supera 12 horas
   - el usuario abre histórico o gráfica
   - faltan campos críticos en `ultimo_dato`

### Ejemplo Starcool detalle

Request:

```http
GET http://161.132.53.51:9051/Starcool/buscar_datos_oficiales/860389050564851
```

Respuesta esperada:

```json
{
  "data": {
    "imei": "860389050564851",
    "fecha_inicial": "2026-11-28T21:00:00-05:00",
    "fecha_final": "2026-11-29T09:00:00-05:00",
    "total_datos": 138,
    "datos": [
      {
        "id": 251812,
        "imei": "860389050564851",
        "set_point": -17.5,
        "temp_supply_1": -17.2,
        "return_air": -17.8,
        "ambient_air": 27.6,
        "relative_humidity": 81.1,
        "co2_reading": 0.4,
        "o2_reading": 20.9,
        "line_voltage": 460,
        "line_frequency": 60,
        "battery_voltage": 12.7,
        "power_state": 1,
        "alarm_present": 0,
        "created_at": "2026-11-29T09:08:44"
      }
    ]
  },
  "code": 200,
  "message": "Datos oficiales recuperados correctamente."
}
```

La diferencia clave es que el detalle ya no se usa para completar toda la flota, sino solo para:

- abrir histórico
- ver series
- soporte
- recuperación de equipos sin dato reciente

---

## Caso C — degradación controlada

Si un equipo no tiene dato reciente, el general debería seguir respondiendo rápido:

```json
{
  "imei": "860389053784506",
  "estado_conexion": "offline",
  "ultima_actualizacion": null,
  "minutos_desde_ultimo_dato": null,
  "power_state_texto": null,
  "en_rango": null,
  "en_defrost": null,
  "ultimo_dato": {
    "set_point": null,
    "temp_supply_1": null,
    "return_air": null,
    "ambient_air": null,
    "relative_humidity": null,
    "co2_reading": null,
    "power_state": null,
    "created_at": null
  }
}
```

Y recién allí `z_temp` podría decidir si pide detalle histórico.

Esto evita que una flota con algunos equipos sin dato deteriore el rendimiento de todos los demás.

---

## Caso D — comportamiento esperado con panel operativo

La interfaz `/ops/` ya está implementada en local. Comportamiento operativo:

- el dashboard de flota consulta:
  - `TermoKing/ultimo_estado_dispositivos/?view=full`
  - `Tunel/ultimo_estado_dispositivos/?view=full`
  - `Starcool/dispositivos/?view=full`
- el panel `/ops/` consulta:
  - salud de servicios (`/api/ops/summary`)
  - jobs recientes + counts
  - dominios pausados
  - latencias recientes (tras probe)
- si Starcool empieza a degradarse:
  - el probe/latencias lo muestran
  - el operador puede reiniciar worker o pausar un dominio pesado
  - el endpoint general sigue apoyado en snapshot y no colapsa con histórico

---

## 13. Conclusiones

1. **El mayor problema actual de `:9051` no es solo volumen**.  
   El cuello de botella principal detectado está en Starcool general por patrón de consulta, no solo por tener más equipos.

2. **La información que falta en el general ya existe en el detalle**.  
   El sistema no está corto de datos; está corto de una buena estrategia de exposición.

3. **El detalle no debe ser la fuente principal del dashboard**.  
   Si `z_temp` tiene que completar por IMEI, la arquitectura no escala.

4. **Los jobs pesados deben vivir fuera del HTTP**.  
   Esto es indispensable para llegar a 1000 telemetrías sin colgar la API.

5. **El siguiente nivel del sistema es un modelo snapshot + workers + histórico separado**.  
   Esa es la forma correcta de tener:
   - consultas rápidas
   - payload completo
   - poco acoplamiento
   - escalado progresivo

6. **La optimización no está completa sin operabilidad**.  
   Además de acelerar endpoints, el sistema necesita un panel para ver salud, detectar bloqueos y reiniciar procesos de forma segura.

---

## 14. Próxima ejecución recomendada

### Hecho en local (fases 1–3)

- Starcool/TK/Túnel con `fleet_latest_*` + `view=compact|full` (default `full`)
- worker externo + HTTP aislado de decode embebido
- panel `/ops/` + API de acciones seguras (smoke OK)
- contrato `z_temp`: `consideracion_api_9051.md` + suite `/ops/ztemp.html`

### Paso inmediato (prod / cierre fase 3)

1. Desplegar cambios a producción y repetir probe bajo carga real.
2. Confirmar en prod que decode y biz no se bloquean mutuamente (heartbeats + jobs).
3. `z_temp` adapta según `consideracion_api_9051.md` y entrega JSON de `/ops/ztemp.html`.

### Meta final

Que `z_temp` pueda consumir `:9051` con confianza, usando los endpoints generales como fuente principal, y que el detalle quede reservado para histórico y soporte sin poner en riesgo la estabilidad operativa.
