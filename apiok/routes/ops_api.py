"""
API de operación / salud para :9051.
"""
from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import RedirectResponse

from apiok import jobs as job_store
from apiok import ops as ops_store

router = APIRouter(prefix="/api/ops", tags=["Ops"])


def _serialize(doc: dict[str, Any]) -> dict[str, Any]:
    out = dict(doc)
    _id = out.pop("_id", None)
    if _id is not None and "id" not in out:
        out["id"] = str(_id)
    for k, v in list(out.items()):
        if hasattr(v, "isoformat"):
            out[k] = v.isoformat()
        elif type(v).__name__ == "ObjectId":
            out[k] = str(v)
    return out


@router.get("")
async def ops_api_root():
    return RedirectResponse(url="/ops/", status_code=302)


@router.get("/summary")
async def ops_summary():
    return await ops_store.build_ops_summary()


@router.get("/health")
async def ops_health():
    summary = await ops_store.build_ops_summary()
    return {
        "status": summary["status"],
        "components": summary["components"],
        "jobs_blocking": summary["jobs"]["blocking"],
        "domains_paused": summary["domains_paused"],
        "port": 9051,
    }


@router.get("/domains")
async def ops_domains():
    return {"domains": await ops_store.list_domain_controls()}


@router.post("/domains/{domain}/pause")
async def ops_pause_domain(domain: str, reason: str = Query("ops ui")):
    doc = await ops_store.set_domain_paused(domain, True, reason=reason)
    return {"ok": True, "domain": _serialize(doc)}


@router.post("/domains/{domain}/resume")
async def ops_resume_domain(domain: str):
    doc = await ops_store.set_domain_paused(domain, False, reason="")
    return {"ok": True, "domain": _serialize(doc)}


@router.post("/stale/mark")
async def ops_mark_stale(max_age_seconds: int = Query(600, ge=60, le=86400)):
    n = await job_store.mark_stale_jobs(max_age_seconds=max_age_seconds)
    return {"stalled_marked": n}


@router.post("/jobs/{job_id}/cancel")
async def ops_cancel_job(job_id: str):
    doc = await job_store.cancel_job(job_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Job no encontrado")
    return {"ok": True, "job": _serialize(doc)}


@router.post("/jobs/{job_id}/requeue")
async def ops_requeue_job(job_id: str):
    doc = await job_store.requeue_job(job_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Job no encontrado")
    return {"ok": True, "job": _serialize(doc)}


@router.post("/workers/apiok_worker/restart")
async def ops_restart_worker(reason: str = Query("ops ui")):
    result = await ops_store.request_worker_restart(reason=reason)
    return {"ok": result.get("status") in ("requested", "restarted"), **result}


@router.post("/probe/generales")
async def ops_probe_generales(base_url: Optional[str] = Query(None)):
    base = base_url or "http://127.0.0.1:9051"
    samples = await ops_store.probe_generales(base_url=base)
    return {"samples": samples, "count": len(samples)}


@router.post("/heartbeat")
async def ops_heartbeat(
    service: str = Query("watchdog"),
    status: str = Query("ok"),
    detail: str = Query(""),
):
    return await ops_store.touch_heartbeat(service, status=status, detail=detail)


@router.get("/indexes")
async def ops_indexes():
    return await ops_store.ensure_indexes()


@router.get("/ztemp-contract")
async def ops_ztemp_contract_spec():
    from apiok.ztemp_contract import contract_spec

    return contract_spec()


@router.post("/ztemp-contract/run")
async def ops_ztemp_contract_run(base_url: Optional[str] = Query(None)):
    import asyncio

    from apiok.ztemp_contract import run_integration_suite

    base = base_url or "http://127.0.0.1:9051"
    return await asyncio.to_thread(run_integration_suite, base)


@router.post("/ztemp-contract/evaluate")
async def ops_ztemp_contract_evaluate(payload: dict[str, Any]):
    from apiok.ztemp_contract import evaluate_report

    return evaluate_report(payload)
