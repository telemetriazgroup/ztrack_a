"""
API de monitor de jobs de procesamiento (lee processor_jobs en la misma Mongo).
Expuesto en :9050 — el worker real corre en :9051 (apiok).
"""
from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import RedirectResponse

from app.database.mongodb import get_database

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])

JOBS = "processor_jobs"
EVENTS = "processor_job_events"


def _serialize(doc: dict[str, Any]) -> dict[str, Any]:
    out = dict(doc)
    out.pop("_id", None)
    for k, v in list(out.items()):
        if hasattr(v, "isoformat"):
            out[k] = v.isoformat()
    return out


@router.get("")
async def jobs_redirect():
    return RedirectResponse(url="/jobs/", status_code=302)


@router.get("/list")
async def list_jobs(
    limit: int = Query(50, ge=1, le=200),
    status: Optional[str] = Query(None),
):
    db = get_database()
    q: dict[str, Any] = {}
    if status:
        q["status"] = status
    cursor = db[JOBS].find(q).sort("created_at", -1).limit(limit)
    rows = [_serialize(d) async for d in cursor]
    return {"jobs": rows, "count": len(rows)}


@router.get("/{job_id}")
async def get_job(job_id: str):
    db = get_database()
    doc = await db[JOBS].find_one({"job_id": job_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Job no encontrado")
    return _serialize(doc)


@router.get("/{job_id}/events")
async def get_job_events(job_id: str, limit: int = Query(200, ge=1, le=1000)):
    db = get_database()
    cursor = db[EVENTS].find({"job_id": job_id}).sort("ts", 1).limit(limit)
    rows = [_serialize(d) async for d in cursor]
    return {"job_id": job_id, "events": rows, "count": len(rows)}
