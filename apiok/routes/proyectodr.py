from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse, JSONResponse, Response

from apiok.functions.proyectodr_config import (
    guardar_config_proyectodr,
    obtener_config_proyectodr,
)
from apiok.functions.proyectodr_layout import (
    guardar_layout_proyectodr,
    obtener_layout_proyectodr,
)
from apiok.functions.termoking import consultar_proyecto_dr, consultar_proyecto_dr_live
from apiok.functions.proyectodr_report_jobs import (
    archivo_reporte_existe,
    cancelar_job,
    iniciar_reporte_masivo,
    obtener_estado_job,
    obtener_job_activo_en_sistema,
    resolver_report_id,
)
from apiok.functions.proyectodr_report_store import (
    CHUNK_DEFAULT_BYTES,
    leer_chunk_reporte,
    listar_reportes,
    obtener_por_report_id,
    report_zip_path,
)
from apiok.models.proyectodr import (
    ProyectoDrConfigSchema,
    ProyectoDrLayoutSchema,
    ProyectoDrReporteMasivoSchema,
)
from apiok.models.termoking import ResponseModel

router = APIRouter()

STATIC_DIR = Path(__file__).resolve().parent.parent / "static" / "proyectodr"


@router.get("/", include_in_schema=False)
async def proyectodr_dashboard():
    """Interfaz gráfica PROYECTO_DR: live, tabla, gráficas y exportación Excel."""
    return FileResponse(STATIC_DIR / "index.html")


@router.get("/config", tags=["ProyectoDR"])
async def proyectodr_obtener_config():
    """Configuración global de visualización (GMT, °F/°C, idioma). Datos en BD: GMT-5."""
    data = await obtener_config_proyectodr()
    return JSONResponse(content={"data": jsonable_encoder(data)})


@router.put("/config", tags=["ProyectoDR"])
async def proyectodr_guardar_config(body: ProyectoDrConfigSchema):
    """Guarda configuración para todos los dispositivos que abran la UI."""
    data = await guardar_config_proyectodr(body.model_dump())
    return JSONResponse(content={"data": jsonable_encoder(data)})


@router.get("/layout", tags=["ProyectoDR"])
async def proyectodr_obtener_layout():
    """Plano de planta: posiciones fijas y asignación slot ↔ equipo reefer."""
    data = await obtener_layout_proyectodr()
    return JSONResponse(content={"data": jsonable_encoder(data)})


@router.put("/layout", tags=["ProyectoDR"])
async def proyectodr_guardar_layout(body: ProyectoDrLayoutSchema):
    """Persiste la asignación de equipos en el plano (modo superusuario)."""
    data = await guardar_layout_proyectodr(body.model_dump())
    return JSONResponse(content={"data": jsonable_encoder(data)})


@router.get(
    "/api/live",
    tags=["ProyectoDR"],
    response_description="Último dato de todos los equipos PROYECTO_DR (UI bajo /proyectodr/).",
)
@router.get("/api/live/", tags=["ProyectoDR"], include_in_schema=False)
async def proyectodr_api_live():
    data = await consultar_proyecto_dr_live()
    return ResponseModel(data, "Último estado PROYECTO_DR recuperado.")


@router.post(
    "/api/reporte-masivo/jobs",
    tags=["ProyectoDR"],
    response_description="Inicia un reporte masivo en segundo plano (un job activo a la vez).",
)
async def proyectodr_api_reporte_masivo_iniciar(body: ProyectoDrReporteMasivoSchema):
    try:
        job = await iniciar_reporte_masivo(body.model_dump())
    except ValueError as exc:
        msg = str(exc)
        status = 409 if "en curso" in msg.lower() or "in progress" in msg.lower() else 400
        raise HTTPException(status_code=status, detail=msg) from exc
    return JSONResponse(
        status_code=202,
        content={"data": job.to_public_dict(), "message": "Reporte masivo iniciado."},
    )


@router.get("/api/reporte-masivo/jobs/activo", tags=["ProyectoDR"])
async def proyectodr_api_reporte_masivo_activo():
    job = await obtener_job_activo_en_sistema()
    if not job:
        return JSONResponse(content={"data": None, "message": "Sin reporte activo."})
    return JSONResponse(content={"data": job.to_public_dict(), "message": "Reporte en curso."})


@router.get("/api/reporte-masivo/archivos", tags=["ProyectoDR"])
async def proyectodr_api_reporte_archivos():
    items = await listar_reportes()
    return JSONResponse(content={"data": items, "message": "Reportes disponibles."})


@router.get("/api/reporte-masivo/archivos/{report_id}/descargar", tags=["ProyectoDR"])
async def proyectodr_api_reporte_archivo_descargar(
    report_id: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(0, ge=0, le=16 * 1024 * 1024),
):
    meta = await obtener_por_report_id(report_id)
    if not meta or meta.get("status") != "ready" or not archivo_reporte_existe(report_id):
        raise HTTPException(status_code=404, detail="Reporte no encontrado en el servidor.")
    path = report_zip_path(report_id)
    filename = meta.get("filename") or f"{report_id}.zip"
    total = path.stat().st_size
    chunk = limit if limit > 0 else CHUNK_DEFAULT_BYTES
    if offset == 0 and chunk >= total:
        return FileResponse(
            path,
            media_type="application/zip",
            filename=filename,
            headers={"X-Report-Total-Size": str(total), "X-Report-Id": report_id},
        )
    data, total = leer_chunk_reporte(report_id, offset, chunk)
    end = offset + len(data) - 1 if data else offset
    headers = {
        "Content-Disposition": f'attachment; filename="{filename}"',
        "X-Report-Total-Size": str(total),
        "X-Report-Offset": str(offset),
        "X-Report-Id": report_id,
        "Accept-Ranges": "bytes",
    }
    if data:
        headers["Content-Range"] = f"bytes {offset}-{end}/{total}"
    status = 206 if offset + len(data) < total else 200
    return Response(content=data, status_code=status, media_type="application/octet-stream", headers=headers)


@router.get("/api/reporte-masivo/jobs/{job_id}", tags=["ProyectoDR"])
async def proyectodr_api_reporte_masivo_estado(job_id: str):
    job = await obtener_estado_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job no encontrado.")
    return JSONResponse(content={"data": job.to_public_dict(), "message": "Estado del reporte."})


@router.post("/api/reporte-masivo/jobs/{job_id}/cancelar", tags=["ProyectoDR"])
async def proyectodr_api_reporte_masivo_cancelar(job_id: str):
    job = await cancelar_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job no encontrado.")
    return JSONResponse(content={"data": job.to_public_dict(), "message": "Cancelación solicitada."})


@router.get(
    "/api/reporte-masivo/jobs/{job_id}/descargar",
    tags=["ProyectoDR"],
    include_in_schema=False,
    response_description="Redirige lógica a descarga por report_id en disco.",
)
async def proyectodr_api_reporte_masivo_descargar(
    job_id: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(0, ge=0, le=16 * 1024 * 1024),
):
    report_id = await resolver_report_id(job_id)
    if not report_id:
        raise HTTPException(status_code=404, detail="Job no encontrado.")
    return await proyectodr_api_reporte_archivo_descargar(report_id, offset=offset, limit=limit)


@router.get(
    "/api/{dispositivo}",
    tags=["ProyectoDR"],
    response_description="Consulta histórica PROYECTO_DR por equipo (UI bajo /proyectodr/).",
)
async def proyectodr_api_dispositivo(
    dispositivo: str,
    fecha_inicio: Optional[str] = Query(
        None,
        description="Inicio (%d-%m-%Y_%H-%M-%S). Sin fechas = últimas 12 h.",
    ),
    fecha_fin: Optional[str] = Query(
        None,
        description="Fin (%d-%m-%Y_%H-%M-%S). Opcional.",
    ),
):
    data = await consultar_proyecto_dr(dispositivo, fecha_inicio, fecha_fin)
    mensaje = (
        "Datos PROYECTO_DR recuperados."
        if data.get("valido")
        else data.get("mensaje", "Consulta PROYECTO_DR.")
    )
    return ResponseModel(data, mensaje)
