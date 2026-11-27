"""
Monitor de jobs de procesamiento — expuesto en :9051 (apiok).

Los procesos pesados (PreTermoking, Procesar_Trama, Driscoll, Starcool, Madurador)
corren en este mismo servicio; el serial UI vive aquí, no en :9050.
"""
from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import RedirectResponse

from apiok import jobs as job_store

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])


def _serialize(doc: dict[str, Any]) -> dict[str, Any]:
    out = dict(doc)
    out.pop("_id", None)
    for k, v in list(out.items()):
        if hasattr(v, "isoformat"):
            out[k] = v.isoformat()
    return out


@router.get("")
async def jobs_api_root():
    return RedirectResponse(url="/jobs/", status_code=302)


@router.get("/list")
async def list_jobs(
    limit: int = Query(50, ge=1, le=200),
    status: Optional[str] = Query(None),
):
    rows = await job_store.list_jobs(limit=limit, status=status)
    return {"jobs": [_serialize(d) for d in rows], "count": len(rows), "port": 9051}


@router.get("/{job_id}")
async def get_job(job_id: str):
    doc = await job_store.get_job(job_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Job no encontrado")
    return _serialize(doc)


@router.get("/{job_id}/events")
async def get_job_events(job_id: str, limit: int = Query(200, ge=1, le=1000)):
    rows = await job_store.list_events(job_id, limit=limit)
    return {
        "job_id": job_id,
        "events": [_serialize(d) for d in rows],
        "count": len(rows),
        "port": 9051,
    }


@router.post("/stale/mark")
async def mark_stale(max_age_seconds: int = Query(600, ge=60, le=86400)):
    """Marca jobs running sin heartbeat como stalled (watchdog / ops)."""
    n = await job_store.mark_stale_jobs(max_age_seconds=max_age_seconds)
    return {"stalled_marked": n}
