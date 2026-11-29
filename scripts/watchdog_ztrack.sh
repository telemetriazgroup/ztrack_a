#!/usr/bin/env bash
# ==============================================================================
# Watchdog ZTRACK — anti-cuelgue / auto-recuperación
# Pensado para cron cada 1–2 min o como loop en contenedor.
#
# Comprueba:
#   - :9050/health y :9051/health
#   - longitud cola Redis (vía health queues)
#   - jobs stalled en Mongo (marca vía APIOK si está up)
# Reinicia contenedores unhealthy / no respondientes.
# ==============================================================================
set -euo pipefail

API_URL="${ZTRACK_API_URL:-http://localhost:9050}"
APIOK_URL="${ZTRACK_APIOK_URL:-http://localhost:9051}"
REDIS_QUEUE_WARN="${ZTRACK_REDIS_QUEUE_WARN:-1000}"
COMPOSE_DIR="${ZTRACK_COMPOSE_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
COMPOSE_FILES="${ZTRACK_COMPOSE_FILES:--f docker-compose.yml -f docker-compose.mongo.yml}"
LOG_TAG="[ztrack-watchdog]"

log() { echo "$(date -Is) $LOG_TAG $*"; }

http_ok() {
  local url="$1"
  local code
  code=$(curl -sS -m 8 -o /dev/null -w '%{http_code}' "$url" || echo 000)
  [[ "$code" == "200" ]]
}

_post_hb() {
  local service="$1" status="$2" detail="$3"
  local enc
  enc=$(printf '%s' "$detail" | sed 's/ /%20/g')
  curl -sS -m 5 -o /dev/null -X POST \
    "${APIOK_URL}/api/ops/heartbeat?service=${service}&status=${status}&detail=${enc}" || true
}

restart_svc() {
  local svc="$1"
  log "Reiniciando servicio: $svc"
  (
    cd "$COMPOSE_DIR"
    # shellcheck disable=SC2086
    docker compose $COMPOSE_FILES restart "$svc" || docker restart "ztrack_a_${svc}" || true
  )
  _post_hb watchdog restart "$svc"
}

# ── API 9050 ────────────────────────────────────────────────────────────────
if http_ok "$API_URL/health"; then
  HEALTH=$(curl -sS -m 8 "$API_URL/health" || echo '{}')
  log "api healthy: $HEALTH"
  # Cola Redis desde health
  MAIN_Q=$(python3 - <<PY
import json,sys
try:
  d=json.loads('''$HEALTH''')
  print(int(d.get('queues',{}).get('main',0) or 0))
except Exception:
  print(0)
PY
)
  if [[ "$MAIN_Q" -gt "$REDIS_QUEUE_WARN" ]]; then
    log "ALERTA cola Redis main=$MAIN_Q > $REDIS_QUEUE_WARN — reiniciando batch"
    restart_svc batch
  fi
else
  log "api :9050 NO responde — reiniciando api"
  restart_svc api
fi

# ── APIOK 9051 ──────────────────────────────────────────────────────────────
if http_ok "$APIOK_URL/health"; then
  log "apiok healthy"
  curl -sS -m 8 -o /dev/null -X POST "$APIOK_URL/api/ops/stale/mark" || true
else
  log "apiok :9051 NO responde — reiniciando apiok (+ workers)"
  restart_svc apiok
  restart_svc apiok_worker_decode
  restart_svc apiok_worker_biz
fi

# ── Contenedores unhealthy ──────────────────────────────────────────────────
for c in ztrack_a_api ztrack_a_apiok ztrack_a_apiok_worker_decode ztrack_a_apiok_worker_biz ztrack_a_batch ztrack_a_redis; do
  status=$(docker inspect -f '{{.State.Health.Status}}{{if not .State.Health}}{{.State.Status}}{{end}}' "$c" 2>/dev/null || echo missing)
  if [[ "$status" == "unhealthy" || "$status" == "exited" ]]; then
    log "$c status=$status — restart"
    docker restart "$c" || true
  fi
done

# ── Workers decode/biz deben estar up ───────────────────────────────────────
if command -v docker >/dev/null 2>&1; then
  for c in ztrack_a_apiok_worker_decode ztrack_a_apiok_worker_biz; do
    if docker ps --format '{{.Names}}' | grep -qx "$c"; then
      :
    else
      log "$c no está up — start/restart"
      docker start "$c" 2>/dev/null || docker restart "$c" || true
    fi
  done
fi

_post_hb watchdog ok "ciclo OK"
log "ciclo OK"
