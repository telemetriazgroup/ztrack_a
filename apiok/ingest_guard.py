"""Bloqueo de ingesta cruda en :9051 — la escritura unificada va a :9050."""
from fastapi import HTTPException

INGEST_GONE_DETAIL = (
    "Ingesta de tramas deshabilitada en :9051. "
    "Enviar POST de telemetría a http://<host>:9050 (ztrack_a). "
    "Este puerto (:9051) solo procesa jobs y consultas legacy."
)


def reject_ingest() -> None:
    raise HTTPException(status_code=410, detail=INGEST_GONE_DETAIL)
