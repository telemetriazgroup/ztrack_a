"""Jobs de reporte masivo PROYECTO_DR (un job en ejecución a la vez; ZIP en disco)."""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional

from apiok.functions.proyectodr_report import ReporteCanceladoError, generar_reporte_masivo_zip
from apiok.functions.proyectodr_report_store import (
    actualizar_progreso_reporte,
    buscar_reporte_listo_por_fingerprint,
    crear_registro_job,
    finalizar_guardado,
    marcar_reporte_cancelado,
    marcar_reporte_fallido,
    obtener_por_job_id,
    report_zip_path,
    _payload_fingerprint,
    REPORTS_COLL,
)


@dataclass
class ReporteMasivoJob:
    job_id: str
    report_id: str
    payload: Dict[str, Any]
    status: str = "pending"
    progress: float = 0.0
    message: str = ""
    filename: Optional[str] = None
    size_bytes: int = 0
    error: Optional[str] = None
    cancel_requested: bool = False
    reused: bool = False
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    total_steps: int = 1
    current_step: int = 0

    def touch(self) -> None:
        self.updated_at = datetime.now()

    def set_progress(self, step: int, message: str) -> None:
        self.current_step = step
        self.message = message
        if self.total_steps > 0:
            self.progress = min(99.0, round(100.0 * step / self.total_steps, 1))
        self.touch()

    def is_cancelled(self) -> bool:
        return self.cancel_requested

    def to_public_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "report_id": self.report_id,
            "status": self.status,
            "progress": self.progress,
            "message": self.message,
            "filename": self.filename,
            "size_bytes": self.size_bytes,
            "error": self.error,
            "reused": self.reused,
            "current_step": self.current_step,
            "total_steps": self.total_steps,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


_jobs: Dict[str, ReporteMasivoJob] = {}
_active_running_job_id: Optional[str] = None
_lock = asyncio.Lock()


def _job_en_ejecucion(job: ReporteMasivoJob) -> bool:
    return job.status in ("pending", "running")


def obtener_job_activo() -> Optional[ReporteMasivoJob]:
    if not _active_running_job_id:
        return None
    job = _jobs.get(_active_running_job_id)
    if not job or not _job_en_ejecucion(job):
        return None
    return job


async def obtener_job_activo_en_sistema() -> Optional[ReporteMasivoJob]:
    mem = obtener_job_activo()
    if mem:
        return mem
    doc = await REPORTS_COLL.find_one({"status": "running"}, {"_id": 0}, sort=[("updated_at", -1)])
    if doc and doc.get("job_id"):
        return await obtener_estado_job(doc["job_id"])
    return None


async def _sync_progreso(job: ReporteMasivoJob) -> None:
    try:
        await actualizar_progreso_reporte(job.job_id, job.progress, job.message)
    except Exception:
        pass


class _JobProgressProxy:
    def __init__(self, job: ReporteMasivoJob):
        self._job = job

    @property
    def total_steps(self) -> int:
        return self._job.total_steps

    @total_steps.setter
    def total_steps(self, val: int) -> None:
        self._job.total_steps = val

    def set_progress(self, step: int, message: str) -> None:
        self._job.set_progress(step, message)
        asyncio.create_task(_sync_progreso(self._job))

    def is_cancelled(self) -> bool:
        return self._job.is_cancelled()


async def iniciar_reporte_masivo(payload: Dict[str, Any]) -> ReporteMasivoJob:
    global _active_running_job_id
    fingerprint = _payload_fingerprint(payload)
    lang = str(payload.get("lang", "es"))

    async with _lock:
        activo = obtener_job_activo()
        if activo is not None:
            raise ValueError("Ya hay un reporte masivo en curso. Espere a que termine o cancélelo.")

        existente = await buscar_reporte_listo_por_fingerprint(fingerprint)
        if existente:
            job_id = uuid.uuid4().hex
            report_id = existente["report_id"]
            job = ReporteMasivoJob(
                job_id=job_id,
                report_id=report_id,
                payload=dict(payload),
                status="done",
                progress=100.0,
                filename=existente.get("filename"),
                size_bytes=int(existente.get("size_bytes") or 0),
                reused=True,
                message=_msg_reused(lang),
            )
            _jobs[job_id] = job
            return job

        report_id = uuid.uuid4().hex
        job_id = uuid.uuid4().hex
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"TUNEL_ZTRACK_reporte_{stamp}.zip"
        job = ReporteMasivoJob(
            job_id=job_id,
            report_id=report_id,
            payload=dict(payload),
            filename=filename,
        )
        _jobs[job_id] = job
        _active_running_job_id = job_id
        await crear_registro_job(
            report_id=report_id,
            job_id=job_id,
            fingerprint=fingerprint,
            payload=payload,
            filename=filename,
        )
        asyncio.create_task(_ejecutar_job(job_id))
        return job


async def _ejecutar_job(job_id: str) -> None:
    global _active_running_job_id
    job = _jobs.get(job_id)
    if not job:
        return
    job.status = "running"
    job.touch()
    lang = str(job.payload.get("lang", "es"))
    proxy = _JobProgressProxy(job)
    try:
        content, filename = await generar_reporte_masivo_zip(job.payload, job=proxy)
        if job.is_cancelled():
            job.status = "cancelled"
            job.message = _msg_cancelled(lang)
            job.progress = 0.0
            await marcar_reporte_cancelado(job_id, job.message)
        else:
            job.filename = filename
            doc = await finalizar_guardado(
                job.report_id,
                job_id,
                content,
                _msg_done(lang),
            )
            job.status = "done"
            job.progress = 100.0
            job.message = _msg_ready(lang)
            job.size_bytes = int(doc.get("size_bytes") or len(content))
            del content
    except ReporteCanceladoError:
        job.status = "cancelled"
        job.message = _msg_cancelled(lang)
        job.progress = 0.0
        await marcar_reporte_cancelado(job_id, job.message)
    except ValueError as exc:
        job.status = "error"
        job.error = str(exc)
        job.message = str(exc)
        await marcar_reporte_fallido(job_id, str(exc), str(exc))
    except Exception as exc:
        job.status = "error"
        job.error = str(exc)
        job.message = str(exc)
        await marcar_reporte_fallido(job_id, str(exc), str(exc))
    finally:
        job.touch()
        async with _lock:
            if _active_running_job_id == job_id:
                _active_running_job_id = None


def _msg_cancelled(lang: str) -> str:
    return "Report cancelled." if lang == "en" else "Reporte cancelado."


def _msg_done(lang: str) -> str:
    return "Report saved on server." if lang == "en" else "Reporte guardado en el servidor."


def _msg_ready(lang: str) -> str:
    return (
        "Report ready — download from «Available reports»."
        if lang == "en"
        else "Reporte listo — descárguelo en «Reportes disponibles»."
    )


def _msg_reused(lang: str) -> str:
    return (
        "This report already exists — download from «Available reports»."
        if lang == "en"
        else "Este reporte ya existe — descárguelo en «Reportes disponibles»."
    )


async def obtener_estado_job(job_id: str) -> Optional[ReporteMasivoJob]:
    job = _jobs.get(job_id)
    if job:
        return job
    doc = await obtener_por_job_id(job_id)
    if not doc:
        return None
    status_map = {
        "running": "running",
        "ready": "done",
        "failed": "error",
        "cancelled": "cancelled",
    }
    st = status_map.get(doc.get("status"), doc.get("status", "error"))
    return ReporteMasivoJob(
        job_id=job_id,
        report_id=doc["report_id"],
        payload=doc.get("payload_summary") or {},
        status=st,
        progress=float(doc.get("progress") or 0),
        message=str(doc.get("message") or ""),
        filename=doc.get("filename"),
        size_bytes=int(doc.get("size_bytes") or 0),
        error=doc.get("error"),
    )


async def cancelar_job(job_id: str) -> Optional[ReporteMasivoJob]:
    job = _jobs.get(job_id)
    if job:
        if job.status in ("done", "cancelled", "error"):
            return job
        if job.status in ("pending", "running"):
            job.cancel_requested = True
            job.message = _msg_cancelled(str(job.payload.get("lang", "es")))
            job.touch()
            return job
    doc = await obtener_por_job_id(job_id)
    if doc and doc.get("status") == "running":
        await marcar_reporte_cancelado(job_id, _msg_cancelled("es"))
    return await obtener_estado_job(job_id)


async def resolver_report_id(job_id: str) -> Optional[str]:
    job = _jobs.get(job_id)
    if job:
        return job.report_id
    doc = await obtener_por_job_id(job_id)
    return doc.get("report_id") if doc else None


def archivo_reporte_existe(report_id: str) -> bool:
    return report_zip_path(report_id).is_file()
