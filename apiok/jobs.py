"""
Registro durable de jobs de procesamiento (serial monitor) + anti-cuelgue.

Colecciones Mongo (misma BD que telemetría):
  - processor_jobs
  - processor_job_events

Protecciones para ~300 IMEIs:
  - cola serial por dominio (un job a la vez)
  - timeout duro por job (APIOK_JOB_TIMEOUT_SECONDS, default 300)
  - heartbeat periódico → mark_stale_jobs puede reiniciar lógica
"""
from __future__ import annotations

import asyncio
import os
import traceback
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable, Optional

from apiok.database import collection

JOBS = "processor_jobs"
EVENTS = "processor_job_events"

# Un job running por dominio a la vez
DOMAIN_LOCKS: dict[str, asyncio.Lock] = {}

DEFAULT_JOB_TIMEOUT = float(os.getenv("APIOK_JOB_TIMEOUT_SECONDS", "300"))
HEARTBEAT_EVERY = float(os.getenv("APIOK_JOB_HEARTBEAT_SECONDS", "15"))
STALE_AFTER = int(os.getenv("APIOK_JOB_STALE_SECONDS", "600"))

JobFn = Callable[..., Awaitable[Any]]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _lock_for(domain: str) -> asyncio.Lock:
    if domain not in DOMAIN_LOCKS:
        DOMAIN_LOCKS[domain] = asyncio.Lock()
    return DOMAIN_LOCKS[domain]


async def append_event(job_id: str, level: str, message: str, **extra: Any) -> None:
    doc = {
        "job_id": job_id,
        "ts": _utcnow(),
        "level": level,
        "message": str(message)[:2000],
        **{k: v for k, v in extra.items() if v is not None},
    }
    try:
        await collection(EVENTS).insert_one(doc)
    except Exception:
        pass


async def update_job(job_id: str, **fields: Any) -> None:
    fields["updated_at"] = _utcnow()
    fields.setdefault("heartbeat_at", fields["updated_at"])
    try:
        await collection(JOBS).update_one({"job_id": job_id}, {"$set": fields})
    except Exception:
        pass


async def create_job(tipo: str, domain: str, meta: Optional[dict] = None) -> str:
    job_id = uuid.uuid4().hex[:16]
    doc = {
        "job_id": job_id,
        "tipo": tipo,
        "domain": domain,
        "status": "pending",
        "created_at": _utcnow(),
        "updated_at": _utcnow(),
        "heartbeat_at": _utcnow(),
        "started_at": None,
        "finished_at": None,
        "progress": 0,
        "processed": 0,
        "errors": 0,
        "last_imei": None,
        "result_summary": None,
        "error": None,
        "meta": meta or {},
        "cancel_requested": False,
        "timeout_seconds": DEFAULT_JOB_TIMEOUT,
    }
    await collection(JOBS).insert_one(doc)
    await append_event(job_id, "info", f"Job creado: {tipo}", domain=domain)
    return job_id


async def _heartbeat_loop(job_id: str, stop: asyncio.Event) -> None:
    while not stop.is_set():
        try:
            await update_job(job_id)
            await append_event(job_id, "debug", "heartbeat")
        except Exception:
            pass
        try:
            await asyncio.wait_for(stop.wait(), timeout=HEARTBEAT_EVERY)
        except asyncio.TimeoutError:
            continue


def _summarize(result: Any) -> Optional[dict]:
    if not isinstance(result, dict):
        return {"type": type(result).__name__}
    keys = (
        "status", "mensaje", "message", "procesados", "processed", "total",
        "limite", "dispositivos", "code",
    )
    summary = {k: result.get(k) for k in keys if k in result}
    return summary or {k: result[k] for k in list(result)[:6]}


async def _execute_with_guards(
    job_id: str,
    coro_factory: Callable[[str], Awaitable[Any]],
    timeout: float,
) -> dict:
    stop = asyncio.Event()
    hb = asyncio.create_task(_heartbeat_loop(job_id, stop), name=f"hb-{job_id}")
    try:
        await update_job(job_id, status="running", started_at=_utcnow())
        await append_event(job_id, "info", f"Job iniciado (timeout={timeout}s)")
        result = await asyncio.wait_for(coro_factory(job_id), timeout=timeout)
        summary = _summarize(result)
        await update_job(
            job_id,
            status="done",
            finished_at=_utcnow(),
            progress=100,
            result_summary=summary,
        )
        await append_event(job_id, "info", "Job finalizado OK", result=summary)
        return {"job_id": job_id, "status": "done", "result": result}
    except asyncio.TimeoutError:
        err = f"Timeout after {timeout}s"
        await update_job(job_id, status="timeout", finished_at=_utcnow(), error=err)
        await append_event(job_id, "error", err)
        return {"job_id": job_id, "status": "timeout", "error": err}
    except Exception as exc:
        err = f"{type(exc).__name__}: {exc}"
        await update_job(job_id, status="failed", finished_at=_utcnow(), error=err[:2000])
        await append_event(job_id, "error", err, traceback=traceback.format_exc()[-3000:])
        return {"job_id": job_id, "status": "failed", "error": err}
    finally:
        stop.set()
        hb.cancel()
        try:
            await hb
        except asyncio.CancelledError:
            pass


async def run_job(
    *,
    tipo: str,
    domain: str,
    coro_factory: Callable[[str], Awaitable[Any]],
    meta: Optional[dict] = None,
    timeout: Optional[float] = None,
) -> dict:
    """Ejecuta el trabajo de forma serial por dominio, con timeout."""
    job_id = await create_job(tipo, domain, meta)
    lock = _lock_for(domain)
    t = timeout if timeout is not None else DEFAULT_JOB_TIMEOUT
    async with lock:
        return await _execute_with_guards(job_id, coro_factory, t)


async def spawn_job(
    *,
    tipo: str,
    domain: str,
    coro_factory: Callable[[str], Awaitable[Any]],
    meta: Optional[dict] = None,
    timeout: Optional[float] = None,
) -> dict:
    """Encola ejecución en background y responde de inmediato."""
    job_id = await create_job(tipo, domain, meta)
    t = timeout if timeout is not None else DEFAULT_JOB_TIMEOUT

    async def _runner_with_id() -> None:
        lock = _lock_for(domain)
        async with lock:
            await _execute_with_guards(job_id, coro_factory, t)

    asyncio.create_task(_runner_with_id(), name=f"job-{tipo}-{job_id}")
    return {
        "job_id": job_id,
        "status": "accepted",
        "tipo": tipo,
        "domain": domain,
        "timeout_seconds": t,
    }


async def list_jobs(limit: int = 50, status: Optional[str] = None) -> list[dict]:
    q: dict[str, Any] = {}
    if status:
        q["status"] = status
    cursor = collection(JOBS).find(q, {"_id": 0}).sort("created_at", -1).limit(limit)
    return await cursor.to_list(length=limit)


async def get_job(job_id: str) -> Optional[dict]:
    return await collection(JOBS).find_one({"job_id": job_id}, {"_id": 0})


async def list_events(job_id: str, limit: int = 200) -> list[dict]:
    cursor = (
        collection(EVENTS)
        .find({"job_id": job_id}, {"_id": 0})
        .sort("ts", 1)
        .limit(limit)
    )
    return await cursor.to_list(length=limit)


async def mark_stale_jobs(max_age_seconds: Optional[int] = None) -> int:
    """Marca jobs running sin heartbeat reciente como stalled."""
    age = max_age_seconds if max_age_seconds is not None else STALE_AFTER
    stale_before = _utcnow() - timedelta(seconds=age)
    res = await collection(JOBS).update_many(
        {
            "status": "running",
            "$or": [
                {"heartbeat_at": {"$lt": stale_before}},
                {"heartbeat_at": {"$exists": False}, "updated_at": {"$lt": stale_before}},
            ],
        },
        {"$set": {"status": "stalled", "updated_at": _utcnow(), "error": "stale heartbeat"}},
    )
    return getattr(res, "modified_count", 0) or 0
