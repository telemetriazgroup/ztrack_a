"""
Operaciones de salud y control para :9051 (/ops).

Acciones seguras (Mongo/flags), sin matar procesos del host de forma ciega.
Reinicio de worker: opcional vía docker CLI si OPS_ALLOW_DOCKER_RESTART=1.
"""
from __future__ import annotations

import asyncio
import os
import subprocess
import time
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.request import urlopen

from apiok.database import collection
from apiok import jobs as job_store

OPS_DOMAIN = "ops_domain_control"
OPS_RESTART = "ops_restart_requests"
OPS_LATENCY = "ops_latency_samples"
OPS_HEARTBEAT = "ops_heartbeats"
FLEET_COLLECTIONS = (
    ("termoking", "fleet_latest_termoking"),
    ("tunel", "fleet_latest_tunel"),
    ("starcool", "fleet_latest_starcool"),
)
WORKER_STALE_SECONDS = int(os.getenv("OPS_WORKER_STALE_SECONDS", "90"))
# CSV de contenedores a reiniciar desde /ops (decode + biz)
_WORKER_CONTAINERS_RAW = os.getenv(
    "OPS_APIOK_WORKER_CONTAINERS",
    os.getenv(
        "OPS_APIOK_WORKER_CONTAINER",
        "ztrack_a_apiok_worker_decode,ztrack_a_apiok_worker_biz",
    ),
)
WORKER_CONTAINERS = [c.strip() for c in str(_WORKER_CONTAINERS_RAW).split(",") if c.strip()]
WORKER_CONTAINER = WORKER_CONTAINERS[0] if WORKER_CONTAINERS else "ztrack_a_apiok_worker_decode"
ALLOW_DOCKER_RESTART = os.getenv("OPS_ALLOW_DOCKER_RESTART", "0").strip() not in ("0", "false", "False")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _iso(v: Any) -> Any:
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return v


def _age_seconds(ts: Any) -> Optional[float]:
    if ts is None:
        return None
    if isinstance(ts, str):
        try:
            ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            return None
    if not hasattr(ts, "timestamp"):
        return None
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return round((_utcnow() - ts).total_seconds(), 1)


async def _safe_create_index(col, keys, **kwargs) -> dict:
    name = kwargs.get("name") or str(keys)
    try:
        got = await col.create_index(keys, **kwargs)
        return {"name": got or name, "ok": True}
    except Exception as exc:
        if kwargs.get("unique"):
            try:
                kw = dict(kwargs)
                kw.pop("unique", None)
                got = await col.create_index(keys, **kw)
                return {"name": got or name, "ok": True, "unique": False, "note": str(exc)[:200]}
            except Exception as exc2:
                return {"name": name, "ok": False, "error": str(exc2)[:200]}
        return {"name": name, "ok": False, "error": str(exc)[:200]}


async def ensure_indexes() -> dict[str, Any]:
    """Índices de snapshot, jobs y colecciones /ops. Idempotente."""
    from pymongo import ASCENDING, DESCENDING

    out: dict[str, Any] = {"fleet_latest": {}, "ops": {}, "jobs": {}}
    for name, coll in FLEET_COLLECTIONS:
        col = collection(coll)
        out["fleet_latest"][name] = [
            await _safe_create_index(col, [("imei", ASCENDING)], unique=True, name="imei_unique"),
            await _safe_create_index(col, [("estado", ASCENDING), ("imei", ASCENDING)], name="estado_imei"),
        ]
    out["ops"]["domain"] = await _safe_create_index(
        collection(OPS_DOMAIN), [("domain", ASCENDING)], unique=True, name="domain_unique"
    )
    out["ops"]["latency_ts"] = await _safe_create_index(
        collection(OPS_LATENCY), [("ts", DESCENDING)], name="ts_desc"
    )
    out["ops"]["restart_created"] = await _safe_create_index(
        collection(OPS_RESTART), [("created_at", DESCENDING)], name="created_at_desc"
    )
    out["ops"]["heartbeat_service"] = await _safe_create_index(
        collection(OPS_HEARTBEAT), [("service", ASCENDING)], unique=True, name="service_unique"
    )
    jobs = collection(job_store.JOBS)
    events = collection(job_store.EVENTS)
    out["jobs"]["job_id"] = await _safe_create_index(jobs, [("job_id", ASCENDING)], unique=True, name="job_id_unique")
    out["jobs"]["status_created"] = await _safe_create_index(
        jobs, [("status", ASCENDING), ("created_at", ASCENDING)], name="status_created"
    )
    out["jobs"]["domain_status"] = await _safe_create_index(
        jobs, [("domain", ASCENDING), ("status", ASCENDING)], name="domain_status"
    )
    out["jobs"]["events_job"] = await _safe_create_index(
        events, [("job_id", ASCENDING), ("ts", DESCENDING)], name="job_id_ts"
    )
    return out


async def touch_heartbeat(service: str, status: str = "ok", detail: str = "") -> dict:
    service = str(service).strip() or "unknown"
    now = _utcnow()
    doc = {
        "service": service,
        "status": status,
        "detail": detail or None,
        "updated_at": now,
    }
    await collection(OPS_HEARTBEAT).update_one({"service": service}, {"$set": doc}, upsert=True)
    return {
        "service": service,
        "status": status,
        "detail": detail or None,
        "updated_at": now.isoformat(),
        "age_seconds": 0,
    }


async def list_heartbeats() -> list[dict]:
    rows = []
    async for doc in collection(OPS_HEARTBEAT).find({}, {"_id": 0}).sort("service", 1):
        ts = doc.get("updated_at")
        age = _age_seconds(ts)
        doc["updated_at"] = _iso(ts)
        doc["age_seconds"] = age
        rows.append(doc)
    return rows


async def last_restart_request() -> Optional[dict]:
    doc = await collection(OPS_RESTART).find_one({}, {"_id": 0}, sort=[("created_at", -1)])
    if not doc:
        return None
    for k, v in list(doc.items()):
        doc[k] = _iso(v)
    return doc


async def list_paused_domains() -> list[str]:
    rows = []
    async for doc in collection(OPS_DOMAIN).find({"paused": True}, {"_id": 0, "domain": 1}):
        d = doc.get("domain")
        if d:
            rows.append(str(d))
    return rows


async def set_domain_paused(domain: str, paused: bool, reason: str = "") -> dict:
    domain = str(domain).strip()
    now = _utcnow()
    doc = {
        "domain": domain,
        "paused": bool(paused),
        "reason": reason or None,
        "updated_at": now,
    }
    await collection(OPS_DOMAIN).update_one({"domain": domain}, {"$set": doc}, upsert=True)
    return doc


async def list_domain_controls() -> list[dict]:
    rows = []
    async for doc in collection(OPS_DOMAIN).find({}, {"_id": 0}).sort("domain", 1):
        if hasattr(doc.get("updated_at"), "isoformat"):
            doc["updated_at"] = doc["updated_at"].isoformat()
        rows.append(doc)
    return rows


async def fleet_snapshot_counts() -> dict[str, Any]:
    out = {}
    for name, coll in FLEET_COLLECTIONS:
        try:
            n = await collection(coll).count_documents({"estado": 1})
            out[name] = {"collection": coll, "activos": n, "status": "ok"}
        except Exception as exc:
            out[name] = {"collection": coll, "activos": 0, "status": f"error: {exc}"}
    return out


async def mongo_ping() -> str:
    try:
        from apiok.database import client

        await client.admin.command("ping")
        return "ok"
    except Exception as exc:
        return f"error: {exc}"


async def request_worker_restart(reason: str = "ops ui") -> dict:
    now = _utcnow()
    targets = list(WORKER_CONTAINERS) or [WORKER_CONTAINER]
    doc = {
        "target": ",".join(targets),
        "targets": targets,
        "status": "requested",
        "reason": reason,
        "created_at": now,
        "updated_at": now,
    }
    ins = await collection(OPS_RESTART).insert_one(doc)
    result = {
        "request_id": str(ins.inserted_id),
        "target": ",".join(targets),
        "targets": targets,
        "status": "requested",
        "docker_attempted": False,
        "docker_ok": False,
        "results": [],
        "message": "Solicitud registrada para watchdog/ops",
    }
    if ALLOW_DOCKER_RESTART:
        result["docker_attempted"] = True
        ok_all = True
        messages = []
        for target in targets:
            try:
                proc = await asyncio.to_thread(
                    subprocess.run,
                    ["docker", "restart", target],
                    capture_output=True,
                    text=True,
                    timeout=45,
                )
                ok = proc.returncode == 0
                msg = (proc.stdout or proc.stderr or "").strip()[:300]
                result["results"].append({"target": target, "ok": ok, "message": msg})
                messages.append(f"{target}:{'ok' if ok else 'fail'}")
                ok_all = ok_all and ok
            except Exception as exc:
                ok_all = False
                result["results"].append({"target": target, "ok": False, "message": str(exc)})
                messages.append(f"{target}:error")
        result["docker_ok"] = ok_all
        result["status"] = "restarted" if ok_all else "failed"
        result["message"] = "; ".join(messages)[:500]
        await collection(OPS_RESTART).update_one(
            {"_id": ins.inserted_id},
            {
                "$set": {
                    "status": result["status"],
                    "updated_at": _utcnow(),
                    "message": result["message"],
                    "results": result["results"],
                }
            },
        )
    return result


async def probe_generales(base_url: str = "http://127.0.0.1:9051") -> list[dict]:
    paths = [
        "/TermoKing/ultimo_estado_dispositivos/?view=compact",
        "/Tunel/ultimo_estado_dispositivos/?view=compact",
        "/Starcool/dispositivos/?view=compact",
    ]
    samples = []
    for path in paths:
        url = base_url.rstrip("/") + path
        t0 = time.perf_counter()
        status = "error"
        code = 0
        try:
            def _get():
                with urlopen(url, timeout=12) as r:
                    return r.status, r.read(64)

            code, _ = await asyncio.to_thread(_get)
            status = "ok" if code == 200 else f"http_{code}"
        except Exception as exc:
            status = f"error:{type(exc).__name__}"
        ms = round((time.perf_counter() - t0) * 1000, 1)
        sample = {
            "path": path,
            "ms": ms,
            "status": status,
            "code": code,
            "ts": _utcnow(),
        }
        samples.append(sample)
        try:
            # insert_one mutates the doc with _id=ObjectId; persist a copy
            await collection(OPS_LATENCY).insert_one(dict(sample))
        except Exception:
            pass
    # serialize ts
    for s in samples:
        s.pop("_id", None)
        if hasattr(s.get("ts"), "isoformat"):
            s["ts"] = s["ts"].isoformat()
    return samples


async def recent_latency(limit: int = 12) -> list[dict]:
    rows = []
    async for doc in collection(OPS_LATENCY).find({}, {"_id": 0}).sort("ts", -1).limit(limit):
        if hasattr(doc.get("ts"), "isoformat"):
            doc["ts"] = doc["ts"].isoformat()
        rows.append(doc)
    return rows


async def build_ops_summary() -> dict:
    mongo = await mongo_ping()
    counts = await job_store.jobs_status_counts()
    paused = await list_paused_domains()
    fleet = await fleet_snapshot_counts()
    recent_jobs = await job_store.list_jobs(limit=15)
    for j in recent_jobs:
        for k, v in list(j.items()):
            if hasattr(v, "isoformat"):
                j[k] = v.isoformat()
    latency = await recent_latency(9)
    heartbeats = await list_heartbeats()
    last_restart = await last_restart_request()
    blocking = int(counts.get("running", 0)) + int(counts.get("claimed", 0)) + int(counts.get("stalled", 0))
    worker_hbs = [
        h
        for h in heartbeats
        if str(h.get("service") or "").startswith("apiok_worker")
    ]
    # Solo cuentan heartbeats frescos (evita orphans del worker mono-dominio antiguo)
    fresh_workers = [
        h for h in worker_hbs if (h.get("age_seconds") or 1e9) <= WORKER_STALE_SECONDS
    ]
    if not worker_hbs:
        worker_status = "no_heartbeat"
    elif not fresh_workers:
        worker_status = "stale"
    else:
        worker_status = "ok"
    workers_detail = {
        h.get("service"): {
            "status": h.get("status"),
            "age_seconds": h.get("age_seconds"),
            "detail": h.get("detail"),
        }
        for h in fresh_workers
    }
    status = "healthy"
    if mongo != "ok" or blocking > 0 or paused or worker_status == "stale":
        status = "attention"
    if mongo != "ok":
        status = "degraded"
    return {
        "status": status,
        "port": 9051,
        "components": {
            "mongodb": mongo,
            "apiok_http": "ok",
            "apiok_worker": worker_status,
            "apiok_workers": workers_detail,
        },
        "jobs": {
            "counts": counts,
            "blocking": blocking,
            "recent": recent_jobs,
        },
        "domains_paused": paused,
        "fleet_latest": fleet,
        "latency_recent": latency,
        "heartbeats": heartbeats,
        "last_restart": last_restart,
        "actions": {
            "cancel_job": "POST /api/ops/jobs/{job_id}/cancel",
            "requeue_job": "POST /api/ops/jobs/{job_id}/requeue",
            "mark_stale": "POST /api/ops/stale/mark",
            "pause_domain": "POST /api/ops/domains/{domain}/pause",
            "resume_domain": "POST /api/ops/domains/{domain}/resume",
            "restart_worker": "POST /api/ops/workers/apiok_worker/restart",
            "probe": "POST /api/ops/probe/generales",
            "heartbeat": "POST /api/ops/heartbeat",
        },
        "ts": _utcnow().isoformat(),
    }
