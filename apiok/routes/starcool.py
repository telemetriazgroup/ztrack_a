from typing import Optional

from fastapi import APIRouter, Body, Query
from fastapi.encoders import jsonable_encoder

from apiok.jobs import spawn_job, run_job
from apiok.functions.starcool import (
    Procesar_Trama_Starcool,
    buscar_datos_oficiales_starcool,
    listar_dispositivos_starcool_oficial,
    ultimo_dato_valido_starcool,
    ultimos_datos_procesados_starcool,
)
from apiok.models.starcool import ErrorResponseModel, ProcesoStarcoolSchema, ResponseModel

router = APIRouter()


@router.post("/Procesar_Trama_Starcool/", response_description="Procesa tramas StarCool en lote.")
async def procesar_trama_starcool_ok(
    datos: ProcesoStarcoolSchema = Body(default=ProcesoStarcoolSchema()),
    wait: int = Query(0, ge=0, le=1),
):
    payload = jsonable_encoder(datos)

    async def _run(_job_id: str):
        return await Procesar_Trama_Starcool(payload)

    if wait:
        return await run_job(tipo="starcool_decode", domain="starcool_decode", coro_factory=_run, meta=payload)
    return await spawn_job(tipo="starcool_decode", domain="starcool_decode", coro_factory=_run, meta=payload)


@router.get(
    "/dispositivos/",
    response_description="Lista general StarCool con último dato por IMEI (dispositivos_STARCOOL_OFICIAL_OK).",
)
async def listar_dispositivos_starcool_ok(
    view: str = Query("full", pattern="^(compact|full)$", description="compact = payload corto; full = ultimo_dato completo"),
):
    data = await listar_dispositivos_starcool_oficial(view=view)
    return ResponseModel(data, "Lista de dispositivos StarCool recuperada correctamente.")


@router.get(
    "/ultimo_estado_dispositivos/",
    response_description="Alias de /dispositivos/ — resumen online/wait/offline y último dato por IMEI.",
)
async def ultimo_estado_dispositivos_starcool_ok(
    view: str = Query("full", pattern="^(compact|full)$", description="compact = payload corto; full = ultimo_dato completo"),
):
    data = await listar_dispositivos_starcool_oficial(view=view)
    return ResponseModel(data, "Último estado por dispositivo recuperado correctamente.")


@router.get(
    "/buscar_datos_oficiales/{imei}",
    response_description="Datos oficiales por IMEI y rango de fechas (default últimas 12 h GMT-5).",
)
async def buscar_datos_oficiales_starcool_ok(
    imei: str,
    fecha_inicial: Optional[str] = Query(None, description="YYYY-MM-DD_HH-MM-SS o DD-MM-YYYY_HH-MM-SS"),
    fecha_final: Optional[str] = Query(None, description="YYYY-MM-DD_HH-MM-SS o DD-MM-YYYY_HH-MM-SS"),
):
    data = await buscar_datos_oficiales_starcool(imei, fecha_inicial, fecha_final)
    if data.get("error"):
        return ErrorResponseModel(data["error"], 400, "Formato de fecha inválido.")
    if data.get("total_datos", 0) == 0:
        return ResponseModel(data, "Sin datos en el rango solicitado.")
    return ResponseModel(data, "Datos oficiales recuperados correctamente.")


@router.get(
    "/ultimo_dato/{imei}",
    response_description="Último registro decodificado válido del equipo.",
)
async def ultimo_dato_starcool_ok(imei: str):
    data = await ultimo_dato_valido_starcool(imei)
    if not data:
        return ErrorResponseModel("Sin datos", 404, f"No hay registros oficiales para IMEI {imei}.")
    return ResponseModel(data, "Último dato recuperado correctamente.")


@router.get(
    "/ultimos_datos/{imei}",
    response_description="Últimos registros procesados del equipo (default 10).",
)
async def ultimos_datos_starcool_ok(
    imei: str,
    limit: int = Query(10, ge=1, le=100, description="Cantidad de registros recientes"),
):
    data = await ultimos_datos_procesados_starcool(imei, limit)
    return ResponseModel(
        {"imei": imei, "total": len(data), "datos": data},
        "Últimos datos procesados recuperados correctamente.",
    )
