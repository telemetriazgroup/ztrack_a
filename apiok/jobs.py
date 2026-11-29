"""
Registro durable de jobs + cola para worker externo.

Diseño anti-cuelgue (:9051 HTTP independiente):
  - HTTP solo crea jobs `pending` (no ejecuta Procesar_Trama en uvicorn).
  - `apiok_worker` reclama jobs y los ejecuta en otro proceso/contenedor.
  - `wait=1` hace poll del estado sin correr el trabajo en el request.

Colecciones: processor_jobs, processor_job_events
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

DOMAIN_LOCKS: dict[str, asyncio.Lock] = {}

DEFAULT_JOB_TIMEOUT = float(os.getenv("APIOK_JOB_TIMEOUT_SECONDS", "300"))
HEARTBEAT_EVERY = float(os.getenv("APIOK_JOB_HEARTBEAT_SECONDS", "15"))
STALE_AFTER = int(os.getenv("APIOK_JOB_STALE_SECONDS", "600"))
# 1 = HTTP no ejecuta jobs (debe existir apiok_worker). Default 1 en Docker.
EXTERNAL_WORKER = os.getenv("APIOK_EXTERNAL_WORKER", "1").strip() not in ("0", "false", "False")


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
        "external_worker": EXTERNAL_WORKER,
    }
    await collection(JOBS).insert_one(doc)
    await append_event(job_id, "info", f"Job creado: {tipo}", domain=domain)
    return job_id


async def _heartbeat_loop(job_id: str, stop: asyncio.Event) -> None:
    while not stop.is_set():
        try:
            await update_job(job_id)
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
        "limite", "dispositivos", "code", "data",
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


async def wait_for_job(job_id: str, timeout: Optional[float] = None) -> dict:
    """Espera a que el worker termine el job (para ?wait=1)."""
    t = timeout if timeout is not None else DEFAULT_JOB_TIMEOUT
    deadline = asyncio.get_event_loop().time() + t
    while asyncio.get_event_loop().time() < deadline:
        doc = await get_job(job_id)
        if not doc:
            return {"job_id": job_id, "status": "failed", "error": "job missing"}
        st = doc.get("status")
        if st in ("done", "failed", "timeout", "stalled"):
            return {
                "job_id": job_id,
                "status": st,
                "result": doc.get("result_summary"),
                "error": doc.get("error"),
            }
        await asyncio.sleep(0.75)
    await update_job(job_id, status="timeout", finished_at=_utcnow(), error="wait_for_job timeout")
    return {"job_id": job_id, "status": "timeout", "error": "wait_for_job timeout"}


async def run_job(
    *,
    tipo: str,
    domain: str,
    coro_factory: Optional[Callable[[str], Awaitable[Any]]] = None,
    meta: Optional[dict] = None,
    timeout: Optional[float] = None,
) -> dict:
    """
    wait=1: encola y espera al worker (o ejecuta local si EXTERNAL_WORKER=0).
    """
    t = timeout if timeout is not None else DEFAULT_JOB_TIMEOUT
    if EXTERNAL_WORKER or coro_factory is None:
        job_id = await create_job(tipo, domain, meta)
        await append_event(job_id, "info", "Encolado para apiok_worker (wait=1)")
        return await wait_for_job(job_id, timeout=t)

    job_id = await create_job(tipo, domain, meta)
    lock = _lock_for(domain)
    async with lock:
        return await _execute_with_guards(job_id, coro_factory, t)


async def spawn_job(
    *,
    tipo: str,
    domain: str,
    coro_factory: Optional[Callable[[str], Awaitable[Any]]] = None,
    meta: Optional[dict] = None,
    timeout: Optional[float] = None,
) -> dict:
    """
    Encola job y responde al instante.
    Con EXTERNAL_WORKER=1 (Docker) NO corre create_task en uvicorn → :9051 no se cuelga.
    """
    t = timeout if timeout is not None else DEFAULT_JOB_TIMEOUT
    job_id = await create_job(tipo, domain, meta)

    if EXTERNAL_WORKER or coro_factory is None:
        await append_event(job_id, "info", "Encolado para apiok_worker (HTTP libre)")
        return {
            "job_id": job_id,
            "status": "accepted",
            "tipo": tipo,
            "domain": domain,
            "timeout_seconds": t,
            "worker": "external",
        }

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
        "worker": "inline",
    }


def _parse_domain_list(raw: Optional[str]) -> list[str]:
    if not raw:
        return []
    return [p.strip() for p in str(raw).split(",") if p.strip()]


async def claim_next_job(
    domains: Optional[list[str]] = None,
    *,
    worker_name: Optional[str] = None,
) -> Optional[dict]:
    """Reclama atómicamente el pending más antiguo.

    - Respeta dominios pausados (`ops_domain_control`).
    - Si `domains` no es vacío, solo reclama esos dominios (workers especializados).
    """
    from pymongo import ReturnDocument

    now = _utcnow()
    query: dict[str, Any] = {"status": "pending"}
    allow = [d for d in (domains or []) if d]
    paused: list[str] = []
    try:
        from apiok.ops import list_paused_domains

        paused = await list_paused_domains()
    except Exception:
        pass
    if allow and paused:
        query["domain"] = {"$in": allow, "$nin": paused}
    elif allow:
        query["domain"] = {"$in": allow}
    elif paused:
        query["domain"] = {"$nin": paused}

    set_fields: dict[str, Any] = {
        "status": "claimed",
        "updated_at": now,
        "heartbeat_at": now,
        "claimed_at": now,
    }
    if worker_name:
        set_fields["claimed_by"] = worker_name

    doc = await collection(JOBS).find_one_and_update(
        query,
        {"$set": set_fields},
        sort=[("created_at", 1)],
        return_document=ReturnDocument.AFTER,
    )
    if doc:
        doc.pop("_id", None)
    return doc


async def execute_claimed_job(doc: dict) -> dict:
    """Ejecuta un job ya claimed usando job_runners."""
    from apiok.job_runners import get_runner

    job_id = doc["job_id"]
    tipo = doc.get("tipo") or ""
    domain = doc.get("domain") or tipo
    meta = doc.get("meta") or {}
    t = float(doc.get("timeout_seconds") or DEFAULT_JOB_TIMEOUT)
    runner = get_runner(tipo)
    if not runner:
        err = f"No runner for tipo={tipo}"
        await update_job(job_id, status="failed", finished_at=_utcnow(), error=err)
        await append_event(job_id, "error", err)
        return {"job_id": job_id, "status": "failed", "error": err}

    async def _factory(_jid: str):
        return await runner(job_id, meta)

    lock = _lock_for(domain)
    async with lock:
        return await _execute_with_guards(job_id, _factory, t)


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
    age = max_age_seconds if max_age_seconds is not None else STALE_AFTER
    stale_before = _utcnow() - timedelta(seconds=age)
    res = await collection(JOBS).update_many(
        {
            "status": {"$in": ["running", "claimed"]},
            "$or": [
                {"heartbeat_at": {"$lt": stale_before}},
                {"heartbeat_at": {"$exists": False}, "updated_at": {"$lt": stale_before}},
            ],
        },
        {"$set": {"status": "stalled", "updated_at": _utcnow(), "error": "stale heartbeat"}},
    )
    return getattr(res, "modified_count", 0) or 0


async def cancel_job(job_id: str) -> Optional[dict]:
    """Solicita cancelación / marca cancelled si aún no terminó."""
    doc = await get_job(job_id)
    if not doc:
        return None
    status = doc.get("status")
    if status in ("done", "failed", "cancelled", "timeout"):
        return doc
    now = _utcnow()
    fields = {
        "cancel_requested": True,
        "updated_at": now,
    }
    if status in ("pending", "claimed", "stalled", "accepted"):
        fields["status"] = "cancelled"
        fields["finished_at"] = now
        fields["error"] = "cancelled by ops"
    await update_job(job_id, **fields)
    await append_event(job_id, "warn", "Cancelación solicitada desde /ops")
    return await get_job(job_id)


async def requeue_job(job_id: str) -> Optional[dict]:
    """Reencola un job stalled/failed/cancelled/timeout como pending."""
    doc = await get_job(job_id)
    if not doc:
        return None
    if doc.get("status") in ("running", "claimed", "pending"):
        return doc
    now = _utcnow()
    await update_job(
        job_id,
        status="pending",
        cancel_requested=False,
        error=None,
        started_at=None,
        finished_at=None,
        claimed_at=None,
        progress=0,
        updated_at=now,
        heartbeat_at=now,
    )
    await append_event(job_id, "info", "Reencolado desde /ops")
    return await get_job(job_id)


async def jobs_status_counts() -> dict[str, int]:
    pipeline = [{"$group": {"_id": "$status", "n": {"$sum": 1}}}]
    out: dict[str, int] = {}
    async for row in collection(JOBS).aggregate(pipeline):
        out[str(row.get("_id") or "unknown")] = int(row.get("n") or 0)
    return out
