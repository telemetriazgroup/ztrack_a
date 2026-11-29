from fastapi import APIRouter, Body, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from apiok.ingest_guard import reject_ingest
from apiok.jobs import spawn_job, run_job
from apiok.functions.tunel import (
    Guardar_Datos,
    Procesar_Trama,
    #retrieve_datos,
    buscar_imei,
    insertar_comando,
    datos_totales,
    grafica_total,
    datos_totales_ok,
    grafica_total_ok,
    buscar_live,
    procesar_data_termoking,
    ultimo_estado_dispositivos_termoking,
    buscar_datos_oficiales,
    comando_control,
)
#Aqui importamos el modelo necesario para la clase 
from apiok.models.tunel import (
    ErrorResponseModel,
    ResponseModel,
    TunelSchema,
    BusquedaSchema,
    ComandoSchema,

)
router = APIRouter()


@router.get("/PreTermoking/", response_description="Pre-proceso Túnel (job serial).")
async def pre_termoking(
    wait: int = Query(0, ge=0, le=1),
):
    async def _run(_job_id: str):
        return await procesar_data_termoking()

    if wait:
        return await run_job(tipo="tunel_pre", domain="tunel_pre", coro_factory=_run)
    return await spawn_job(tipo="tunel_pre", domain="tunel_pre", coro_factory=_run)

@router.post("/live/", response_description="Datos agregados a la base de datos.")
async def buscar_live_ok(datos: BusquedaSchema = Body(...)):
    datos = jsonable_encoder(datos)   
    new_notificacion = await buscar_live(datos)
    return new_notificacion


@router.post("/comando/", response_description="Datos agregados a la base de datos.")
async def add_comando(datos: ComandoSchema = Body(...)):
    datos = jsonable_encoder(datos)   
    new_notificacion = await insertar_comando(datos)
    return new_notificacion

@router.post("/", response_description="Ingesta deshabilitada en :9051 — usar :9050.")
async def add_data(datos: TunelSchema = Body(...)):
    reject_ingest()

@router.post("/imei/", response_description="Datos agregados a la base de datos.")
async def buscar_imei_ok(datos: BusquedaSchema = Body(...)):
    datos = jsonable_encoder(datos)   
    new_notificacion = await buscar_imei(datos)
    return new_notificacion

@router.post("/ListarTabla/", response_description="Datos agregados a la base de datos.")
async def buscar_tabla_ok(datos: BusquedaSchema = Body(...)):
    datos = jsonable_encoder(datos)   
    new_notificacion = await datos_totales(datos)
    return new_notificacion

@router.post("/ListarTablaOK/", response_description="Datos agregados a la base de datos.")
async def buscar_tabla_okok(datos: BusquedaSchema = Body(...)):
    datos = jsonable_encoder(datos)   
    new_notificacion = await datos_totales_ok(datos)
    return new_notificacion

@router.post("/ListarGrafica/", response_description="Datos agregados a la base de datos.")
async def buscar_grafica_ok(datos: BusquedaSchema = Body(...)):
    datos = jsonable_encoder(datos)   
    new_notificacion = await grafica_total(datos)
    return new_notificacion

@router.post("/ListarGraficaOK/", response_description="Datos agregados a la base de datos.")
async def buscar_grafica_okok(datos: BusquedaSchema = Body(...)):
    datos = jsonable_encoder(datos)   
    new_notificacion = await grafica_total_ok(datos)
    return new_notificacion

@router.get("/procesar_termo_king", response_description="Decodifica tramas Túnel (job serial).")
async def procesar_termo(
    wait: int = Query(0, ge=0, le=1),
    limite: int = Query(500, ge=1, le=20000),
):
    async def _run(_job_id: str):
        return await Procesar_Trama(limite=limite)

    meta = {"limite": limite}
    if wait:
        return await run_job(tipo="tunel_decode", domain="tunel_decode", coro_factory=_run, meta=meta)
    return await spawn_job(tipo="tunel_decode", domain="tunel_decode", coro_factory=_run, meta=meta)


@router.get("/ultimo_estado_dispositivos/", response_description="Resumen y último estado por dispositivo para tabla.")
async def ultimo_estado_dispositivos_ok(
    view: str = Query("full", pattern="^(compact|full)$", description="full = ultimo_dato completo (igual detalle); compact = payload corto"),
):
    """
    Resumen: total, online/wait/offline (GMT-5), en_defrost, power_on/power_off.
    Por dispositivo: campos elementales, power_state (on/off), en_rango (±5 vs set_point), en_defrost.
    """
    data = await ultimo_estado_dispositivos_termoking(view=view)
    return ResponseModel(data, "Último estado por dispositivo recuperado correctamente.") 


@router.get("/buscar_datos_oficiales/{imei}", response_description="Datos recuperados")
async def buscar_datos_oficiales_ok(imei:str, fecha_inicial:str = None, fecha_final:str = None):
    data = await buscar_datos_oficiales(imei, fecha_inicial, fecha_final)
    return ResponseModel(data, "Datos oficiales recuperados correctamente.")

@router.get("/comando_control_tunel/{unit}", response_description="Datos recuperados")
async def comando_control_ok(unit:str, tipo:str = None, dato:str = None):
    data = await comando_control(unit, tipo, dato)
    return ResponseModel(data, "Datos oficiales recuperados correctamente.")