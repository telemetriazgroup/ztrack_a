from enum import Enum
from typing import Optional

from fastapi import APIRouter, Body, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from apiok.ingest_guard import reject_ingest
from apiok.jobs import spawn_job, run_job
from apiok.functions.termoking import (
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
    datos_general,
    procesar_data_termoking,
    controlar_etileno_miami_ics,
    procesar_data_madurador_miami,
    procesos_madurador,
    get_proceso,
    consultar_trama_ultimo,
    consultar_starcool_cerro_prieto,
    series_temporales_cerro_prieto,
    series_temporales_cerro_prieto_sector,
    ultimo_estado_dispositivos_termoking,
    buscar_datos_oficiales,
    comando_control,
    procesar_driscoll_tunel,
    consultar_driscoll_tunel,
    consultar_driscoll_live,
    procesar_proyecto_dr,
    consultar_proyecto_dr,
    consultar_proyecto_dr_live,
)
#Aqui importamos el modelo necesario para la clase 
from apiok.models.termoking import (
    ErrorResponseModel,
    ResponseModel,
    TermoKingSchema,
    BusquedaSchema,
    BusquedaGeneral,
    ComandoSchema,
    BusquedaSchema_proceso,

)
router = APIRouter()


class CerroPrietoSector(str, Enum):
    """Nombres de sector en colección cerro_prieto (series para gráficas)."""

    starcool_cerro_prieto = "starcool_cerro_prieto"
    atmosfera_controlada = "atmosfera_controlada"
    inyectores = "inyectores"
    madurador = "madurador"


class DispositivoDriscoll(str, Enum):
    """Equipos reefer del proyecto PROYECTO_TUNEL_OB (Driscoll)."""

    TUNEL111 = "TUNEL111"
    TUNEL222 = "TUNEL222"
    TUNEL333 = "TUNEL333"
    TUNEL444 = "TUNEL444"
    TUNEL555 = "TUNEL555"
    AREA111 = "AREA111"
    AREA222 = "AREA222"
    AREA333 = "AREA333"


class DispositivoProyectoDr(str, Enum):
    """Equipos reefer del proyecto PROYECTO_DR (túnel planta)."""

    TUNEL111 = "TUNEL111"
    TUNEL222 = "TUNEL222"
    TUNEL333 = "TUNEL333"
    TUNEL444 = "TUNEL444"
    TUNEL555 = "TUNEL555"
    TUNEL666 = "TUNEL666"
    TUNEL777 = "TUNEL777"
    TUNEL888 = "TUNEL888"
    TUNEL999 = "TUNEL999"
    TUNELAAA = "TUNELAAA"
    AREA111 = "AREA111"
    AREA222 = "AREA222"
    LOADING = "LOADING"
    PRETUNEL = "PRETUNEL"


@router.post("/ConsultarStarcool/", response_description="Datos agregados a la base de datos.")
async def consultar_starcool_cerro_prieto_ok(datos: BusquedaGeneral = Body(...)):
    datos = jsonable_encoder(datos)   
    new_notificacion = await consultar_starcool_cerro_prieto(datos)
    return new_notificacion


@router.get(
    "/CerroPrietoSeries/{imei}",
    response_description="Series temporales cerro_prieto por sector (0 como null para gráficas).",
)
async def cerro_prieto_series_ok(
    imei: str,
    start_date: Optional[str] = Query(
        None,
        description="Inicio (formato %d-%m-%Y_%H-%M-%S, hora en GMT-5 como en BD). Opcional; sin fechas = últimas 12 h en GMT-5.",
    ),
    end_date: Optional[str] = Query(
        None,
        description="Fin (formato %d-%m-%Y_%H-%M-%S, hora en GMT-5 como en BD). Opcional.",
    ),
):
    data = await series_temporales_cerro_prieto(imei, start_date, end_date)
    if not data:
        return ResponseModel({}, "IMEI vacío o sin datos en el rango.")
    return ResponseModel(data, "Series cerro_prieto recuperadas.")


@router.get(
    "/CerroPrietoSeries/{imei}/{sector}",
    response_description="Series de un solo sector (fechas + arrays por clave; 0 como null).",
)
async def cerro_prieto_series_sector_ok(
    imei: str,
    sector: CerroPrietoSector,
    start_date: Optional[str] = Query(
        None,
        description="Inicio (formato %d-%m-%Y_%H-%M-%S, GMT-5). Opcional; sin fechas = últimas 12 h GMT-5.",
    ),
    end_date: Optional[str] = Query(
        None,
        description="Fin (formato %d-%m-%Y_%H-%M-%S, GMT-5). Opcional.",
    ),
):
    data = await series_temporales_cerro_prieto_sector(
        imei, sector.value, start_date, end_date
    )
    if not data:
        return ResponseModel({}, "IMEI vacío.")
    return ResponseModel(data, f"Series cerro_prieto ({sector.value}) recuperadas.")


@router.get("/ConsultarUltimaTrama/{imei}", response_description="Datos recuperados")
async def consultar_trama_ultimo_ok(imei:str):
    notificacions = await consultar_trama_ultimo(imei)
    if notificacions:
        return ResponseModel(notificacions, "Datos  recuperados exitosamente.")
    return ResponseModel(notificacions, "Lista vacía devuelta")



@router.post("/General/", response_description="Datos agregados a la base de datos.")
async def buscar_tabla_ok(datos: BusquedaGeneral = Body(...)):
    datos = jsonable_encoder(datos)   
    new_notificacion = await datos_general(datos)
    return new_notificacion




@router.get("/PreTermoking/", response_description="Pre-proceso TermoKing (job serial).")
async def pre_termoking(
    wait: int = Query(0, ge=0, le=1, description="1 = esperar resultado (cron legacy); 0 = async job_id"),
):
    async def _run(_job_id: str):
        return await procesar_data_termoking()

    if wait:
        return await run_job(tipo="termoking_pre", domain="termoking_pre", coro_factory=_run)
    return await spawn_job(tipo="termoking_pre", domain="termoking_pre", coro_factory=_run)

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
async def add_data(datos: TermoKingSchema = Body(...)):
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

@router.get("/procesar_termo_king", response_description="Decodifica tramas TermoKing (job serial).")
async def procesar_termo(
    wait: int = Query(0, ge=0, le=1),
    limite: int = Query(500, ge=1, le=20000, description="Máximo de tramas a procesar por ejecución."),
):
    async def _run(_job_id: str):
        return await Procesar_Trama(limite=limite)

    meta = {"limite": limite}
    if wait:
        return await run_job(tipo="termoking_decode", domain="termoking_decode", coro_factory=_run, meta=meta)
    return await spawn_job(tipo="termoking_decode", domain="termoking_decode", coro_factory=_run, meta=meta)


@router.get("/controlar_etileno_ics", response_description="Datos agregados a la base de datos.")
async def controlar_etileno_ics():
    new_notificacion = await controlar_etileno_miami_ics()
    return new_notificacion

@router.get("/controlar_etileno_ics", response_description="Datos agregados a la base de datos.")
async def controlar_etileno_ics():
    new_notificacion = await controlar_etileno_miami_ics()
    return new_notificacion

@router.get("/procesar_data_madurador_miami", response_description="Datos agregados a la base de datos.")
async def procesar_data_madurador_miami_ok():
    new_notificacion = await procesar_data_madurador_miami()
    return new_notificacion


@router.post("/SolicitarProceso/", response_description="Datos agregados a la base de datos.")
async def procesos_madurador_ok(datos: BusquedaSchema_proceso = Body(...)):
    datos = jsonable_encoder(datos)   
    new_notificacion = await procesos_madurador(datos)
    return new_notificacion

@router.get("/datos_proceso/{id}", response_description="Datos recuperados")
async def get_proceso_ok(id:str):
    notificacions = await get_proceso(id)
    if notificacions:
        return ResponseModel(notificacions, "Datos  recuperados exitosamente.")
    return ResponseModel(notificacions, "Lista vacía devuelta")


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

#buscar por rango de fecha inicial y final los datos oficiales por imei fecha_inicial y fecha_final son opcionales

@router.get("/buscar_datos_oficiales/{imei}", response_description="Datos recuperados")
async def buscar_datos_oficiales_ok(imei:str, fecha_inicial:str = None, fecha_final:str = None):
    data = await buscar_datos_oficiales(imei, fecha_inicial, fecha_final)
    return ResponseModel(data, "Datos oficiales recuperados correctamente.")

@router.get("/comando_control/{unit}", response_description="Datos recuperados")
async def comando_control_ok(unit:str, tipo:str = None, dato:str = None):
    data = await comando_control(unit, tipo, dato)
    return ResponseModel(data, "Datos oficiales recuperados correctamente.")


@router.get(
    "/procesar_driscoll_tunel/",
    response_description="Procesa tramas PROYECTO_TUNEL_OB y distribuye en GENERAL_{d4}.",
)
async def procesar_driscoll_tunel_ok(
    limite: int = Query(500, ge=1, le=50000, description="Máximo de tramas por ejecución (default 500)."),
    wait: int = Query(0, ge=0, le=1),
):
    """
    Lee hasta N registros sin procesar Driscoll (mes actual y anterior),
    decodifica d1 y guarda en GENERAL_TUNEL111, GENERAL_AREA111, etc.
    """
    async def _run(_job_id: str):
        data = await procesar_driscoll_tunel(limite=limite)
        return ResponseModel(data, "Procesamiento Driscoll completado.")

    meta = {"limite": limite}
    if wait:
        return await run_job(tipo="driscoll", domain="driscoll", coro_factory=_run, meta=meta)
    return await spawn_job(tipo="driscoll", domain="driscoll", coro_factory=_run, meta=meta)


@router.get(
    "/driscoll/{dispositivo}",
    response_description="Consulta datos decodificados y series para gráficas.",
)
async def consultar_driscoll_ok(
    dispositivo: DispositivoDriscoll,
    fecha_inicio: Optional[str] = Query(
        None,
        description="Inicio (%d-%m-%Y_%H-%M-%S). Sin fechas = últimas 12 h.",
    ),
    fecha_fin: Optional[str] = Query(
        None,
        description="Fin (%d-%m-%Y_%H-%M-%S). Opcional.",
    ),
):
    """
    Retorna `datos` (tabla con fecha_trama por punto) y `grafica`
    (`fechas` + `series` por etiqueta) listos para Chart.js.
    """
    data = await consultar_driscoll_tunel(dispositivo.value, fecha_inicio, fecha_fin)
    mensaje = (
        "Datos Driscoll recuperados."
        if data.get("valido")
        else data.get("mensaje", "Consulta Driscoll.")
    )
    return ResponseModel(data, mensaje)


@router.get(
    "/driscoll_live/",
    response_description="Último dato de todos los equipos Driscoll (GENERAL_live).",
)
async def consultar_driscoll_live_todos():
    data = await consultar_driscoll_live()
    return ResponseModel(data, "Último estado Driscoll recuperado.")


@router.get(
    "/driscoll_live/{dispositivo}",
    response_description="Último dato de un equipo Driscoll (AREA111, TUNEL111, …).",
)
async def consultar_driscoll_live_uno(dispositivo: DispositivoDriscoll):
    data = await consultar_driscoll_live(dispositivo.value)
    mensaje = (
        "Último estado recuperado."
        if data.get("valido") and data.get("ultimo")
        else data.get("mensaje", "Sin datos en live.")
    )
    return ResponseModel(data, mensaje)


@router.get(
    "/procesar_proyecto_dr/",
    response_description="Procesa tramas PROYECTO_DR y distribuye en DRISCOLL_{d4}.",
)
async def procesar_proyecto_dr_ok(
    limite: int = Query(500, ge=1, le=50000, description="Máximo de tramas por ejecución (default 500)."),
    wait: int = Query(0, ge=0, le=1),
):
    async def _run(_job_id: str):
        data = await procesar_proyecto_dr(limite=limite)
        return ResponseModel(data, "Procesamiento PROYECTO_DR completado.")

    meta = {"limite": limite}
    if wait:
        return await run_job(tipo="proyecto_dr", domain="proyecto_dr", coro_factory=_run, meta=meta)
    return await spawn_job(tipo="proyecto_dr", domain="proyecto_dr", coro_factory=_run, meta=meta)


@router.get(
    "/proyecto_dr/{dispositivo}",
    response_description="Consulta datos decodificados PROYECTO_DR y series para gráficas.",
)
async def consultar_proyecto_dr_ok(
    dispositivo: DispositivoProyectoDr,
    fecha_inicio: Optional[str] = Query(
        None,
        description="Inicio (%d-%m-%Y_%H-%M-%S). Sin fechas = últimas 12 h.",
    ),
    fecha_fin: Optional[str] = Query(
        None,
        description="Fin (%d-%m-%Y_%H-%M-%S). Opcional.",
    ),
):
    data = await consultar_proyecto_dr(dispositivo.value, fecha_inicio, fecha_fin)
    mensaje = (
        "Datos PROYECTO_DR recuperados."
        if data.get("valido")
        else data.get("mensaje", "Consulta PROYECTO_DR.")
    )
    return ResponseModel(data, mensaje)


@router.get(
    "/proyecto_dr_live/",
    response_description="Último dato de todos los equipos PROYECTO_DR.",
)
async def consultar_proyecto_dr_live_todos():
    data = await consultar_proyecto_dr_live()
    return ResponseModel(data, "Último estado PROYECTO_DR recuperado.")


@router.get(
    "/proyecto_dr_live/{dispositivo}",
    response_description="Último dato de un equipo PROYECTO_DR.",
)
async def consultar_proyecto_dr_live_uno(dispositivo: DispositivoProyectoDr):
    data = await consultar_proyecto_dr_live(dispositivo.value)
    mensaje = (
        "Último estado recuperado."
        if data.get("valido") and data.get("ultimo")
        else data.get("mensaje", "Sin datos en live.")
    )
    return ResponseModel(data, mensaje)
