"""Almacenamiento en disco y catálogo Mongo de reportes masivos PROYECTO_DR."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from apiok.database import collection

REPORT_STORE_DIR = Path(__file__).resolve().parent.parent / "data" / "proyectodr_reportes"
try:
    REPORT_STORE_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    import tempfile
    REPORT_STORE_DIR = Path(tempfile.gettempdir()) / "proyectodr_reportes"
    REPORT_STORE_DIR.mkdir(parents=True, exist_ok=True)

REPORTS_COLL = collection("proyectodr_reports")
CHUNK_DEFAULT_BYTES = 4 * 1024 * 1024
MAX_STORED_REPORTS = 40


def _payload_fingerprint(payload: Dict[str, Any]) -> str:
    plan_key = "upload" if payload.get("plan_image_base64") else (
        "saved" if payload.get("incluir_plano_guardado", True) else "none"
    )
    key = {
        "dispositivos": sorted(str(d).upper() for d in (payload.get("dispositivos") or [])),
        "meses": sorted(str(m) for m in (payload.get("meses") or [])),
        "tz_offset": int(payload.get("tz_offset", -5)),
        "temp_unit": str(payload.get("temp_unit", "F")).upper(),
        "lang": str(payload.get("lang", "es")),
        "plan": plan_key,
    }
    raw = json.dumps(key, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _safe_report_id(report_id: str) -> str:
    if not re.fullmatch(r"[a-f0-9]{32}", report_id or ""):
        raise ValueError("report_id no válido")
    return report_id


def report_zip_path(report_id: str) -> Path:
    rid = _safe_report_id(report_id)
    return REPORT_STORE_DIR / f"{rid}.zip"


def _payload_summary(payload: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(payload)
    if "plan_image_base64" in out:
        out["plan_image_base64"] = "[omitted]"
    return out


async def buscar_reporte_listo_por_fingerprint(fingerprint: str) -> Optional[Dict[str, Any]]:
    doc = await REPORTS_COLL.find_one(
        {"fingerprint": fingerprint, "status": "ready"},
        {"_id": 0},
        sort=[("created_at", -1)],
    )
    if not doc:
        return None
    path = report_zip_path(doc["report_id"])
    if not path.is_file():
        return None
    size = path.stat().st_size
    if doc.get("size_bytes") != size:
        await REPORTS_COLL.update_one(
            {"report_id": doc["report_id"]},
            {"$set": {"size_bytes": size, "updated_at": datetime.now()}},
        )
        doc["size_bytes"] = size
    return doc


async def crear_registro_job(
    *,
    report_id: str,
    job_id: str,
    fingerprint: str,
    payload: Dict[str, Any],
    filename: str,
) -> None:
    now = datetime.now()
    doc = {
        "report_id": report_id,
        "job_id": job_id,
        "fingerprint": fingerprint,
        "filename": filename,
        "status": "running",
        "size_bytes": 0,
        "payload_summary": _payload_summary(payload),
        "progress": 0.0,
        "message": "",
        "error": None,
        "created_at": now,
        "updated_at": now,
    }
    await REPORTS_COLL.insert_one(doc)


async def actualizar_progreso_reporte(job_id: str, progress: float, message: str) -> None:
    await REPORTS_COLL.update_one(
        {"job_id": job_id},
        {"$set": {"progress": progress, "message": message, "updated_at": datetime.now()}},
    )


async def marcar_reporte_listo(
    job_id: str,
    *,
    size_bytes: int,
    message: str,
) -> Optional[Dict[str, Any]]:
    now = datetime.now()
    await REPORTS_COLL.update_one(
        {"job_id": job_id},
        {
            "$set": {
                "status": "ready",
                "size_bytes": size_bytes,
                "progress": 100.0,
                "message": message,
                "updated_at": now,
                "ready_at": now,
            },
            "$unset": {"error": ""},
        },
    )
    return await REPORTS_COLL.find_one({"job_id": job_id}, {"_id": 0})


async def marcar_reporte_fallido(job_id: str, error: str, message: str) -> None:
    await REPORTS_COLL.update_one(
        {"job_id": job_id},
        {
            "$set": {
                "status": "failed",
                "error": error,
                "message": message,
                "updated_at": datetime.now(),
            },
        },
    )


async def marcar_reporte_cancelado(job_id: str, message: str) -> None:
    await REPORTS_COLL.update_one(
        {"job_id": job_id},
        {"$set": {"status": "cancelled", "message": message, "updated_at": datetime.now()}},
    )


async def obtener_por_job_id(job_id: str) -> Optional[Dict[str, Any]]:
    return await REPORTS_COLL.find_one({"job_id": job_id}, {"_id": 0})


async def obtener_por_report_id(report_id: str) -> Optional[Dict[str, Any]]:
    rid = _safe_report_id(report_id)
    return await REPORTS_COLL.find_one({"report_id": rid}, {"_id": 0})


async def listar_reportes(limit: int = 30) -> List[Dict[str, Any]]:
    cursor = REPORTS_COLL.find(
        {"status": "ready"},
        {"_id": 0, "plan_image_base64": 0},
    ).sort("ready_at", -1).limit(limit)
    out: List[Dict[str, Any]] = []
    async for doc in cursor:
        path = report_zip_path(doc["report_id"])
        if path.is_file():
            doc["size_bytes"] = path.stat().st_size
            out.append(doc)
    return out


def guardar_zip_en_disco(report_id: str, content: bytes) -> int:
    path = report_zip_path(report_id)
    path.write_bytes(content)
    return path.stat().st_size


def leer_chunk_reporte(report_id: str, offset: int, limit: int) -> tuple[bytes, int]:
    path = report_zip_path(report_id)
    if not path.is_file():
        raise FileNotFoundError("Archivo de reporte no encontrado")
    total = path.stat().st_size
    if offset < 0:
        offset = 0
    if offset >= total:
        return b"", total
    read_len = min(limit, total - offset)
    with path.open("rb") as fh:
        fh.seek(offset)
        data = fh.read(read_len)
    return data, total


async def _podar_reportes_antiguos() -> None:
    cursor = REPORTS_COLL.find({"status": "ready"}, {"report_id": 1}).sort("ready_at", -1)
    ids: List[str] = []
    async for doc in cursor:
        ids.append(doc["report_id"])
    if len(ids) <= MAX_STORED_REPORTS:
        return
    for rid in ids[MAX_STORED_REPORTS:]:
        await REPORTS_COLL.delete_one({"report_id": rid})
        path = report_zip_path(rid)
        if path.is_file():
            path.unlink(missing_ok=True)


async def finalizar_guardado(report_id: str, job_id: str, content: bytes, message: str) -> Dict[str, Any]:
    size = guardar_zip_en_disco(report_id, content)
    doc = await marcar_reporte_listo(job_id, size_bytes=size, message=message)
    await _podar_reportes_antiguos()
    if not doc:
        doc = await obtener_por_report_id(report_id) or {}
    doc["size_bytes"] = size
    return doc
