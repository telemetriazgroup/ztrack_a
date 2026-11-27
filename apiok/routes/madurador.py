from enum import Enum
from typing import Optional

from fastapi import APIRouter, Body, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from apiok.jobs import spawn_job, run_job
from apiok.functions.madurador import (
    agregar_dispositivo_aprobado,
    Procesar_Madurador_Miami,
    editar_dispositivo_aprobado_id,
    eliminar_dispositivo_aprobado_id,
    listar_dispositivos_aprobados,
    listar_dispositivos_proceso,
    buscar_por_imei_proceso,
    buscar_datos_madurador_rango,
    crear_empresa,
    agregar_identificador_empresa_imei,
    listar_dispositivos_proceso_identificador_empresa,
    listar_dispositivos_proceso_identificador_empresa_ok,
    Procesar_Madurador_Miami_ok,
    listar_empresas,
    editar_empresa_identificador,
    pre_proceso_genset,
    Procesar_Madurador_Miami_tk,
    actualizar_sp_etileno_por_imei,
    actualizar_proceso_tipo_por_imei,
    actualizar_id_proceso_por_imei,
    listar_acciones_etileno,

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

@router.get("/listar_empresas/", response_description="Datos listados de las empresas.")
async def listar_empresas_ok():
    print("listar empresas desde ruta")
    new_notificacion = await listar_empresas()
    return new_notificacion

@router.post("/editar_empresa_identificador/", response_description="Datos agregados a la base de datos.")
async def editar_empresa_identificador_ok(identificador:str, nombre:str, descripcion:str, estado:int):
    print("identificador desde ruta")
    print("nombre desde ruta")
    print("descripcion desde ruta")
    print("estado desde ruta")
    new_notificacion = await editar_empresa_identificador(identificador, nombre, descripcion, estado)
    return new_notificacion
@router.post("/crear_empresa/", response_description="Datos agregados a la base de datos.")
async def crear_empresa_ok(nombre:str, descripcion:str, estado:int, identificador:str):
    print("nombre desde ruta")
    print("descripcion desde ruta")
    print("estado desde ruta")
    print("identificador desde ruta")
    new_notificacion = await crear_empresa(nombre, descripcion, estado, identificador)
    return new_notificacion

@router.post("/agregar_identificador_empresa_imei/", response_description="Datos agregados a la base de datos.")
async def agregar_identificador_empresa_imei_ok(imei:str, identificador:str):
    print("imei desde ruta")
    print("identificador desde ruta")
    new_notificacion = await agregar_identificador_empresa_imei(imei, identificador)
    return new_notificacion

@router.get("/listar_dispositivos_proceso_identificador_empresa/", response_description="Datos listados de los dispositivos en proceso por identificador de empresa (colección proceso_madurador).")
async def listar_dispositivos_proceso_identificador_empresa_route(identificador: str):
    new_notificacion = await listar_dispositivos_proceso_identificador_empresa(identificador)
    return new_notificacion


@router.get(
    "/listar_dispositivos_proceso_identificador_empresa_ok/",
    response_description="Listado estilo datos_dispositivos: resumen + dispositivos (colección proceso_madurador_ok).",
)
async def listar_dispositivos_proceso_identificador_empresa_ok_route(identificador: str):
    return await listar_dispositivos_proceso_identificador_empresa_ok(identificador)


@router.post("/agregar_dispositivo_aprobado/", response_description="Datos agregados a la base de datos.")
async def agregar_dispositivo_aprobado_ok(imei:str):
    print("imei desde ruta")
    new_notificacion = await agregar_dispositivo_aprobado(imei)
    return new_notificacion

@router.get("/listar_dispositivos_aprobados/", response_description="Datos listados de los dispositivos aprobados.")
async def listar_dispositivos_aprobados_ok():
    new_notificacion = await listar_dispositivos_aprobados()
    return new_notificacion

@router.get("/listar_dispositivos_proceso/", response_description="Datos listados de los dispositivos en proceso.")
async def listar_dispositivos_proceso_ok():
    new_notificacion = await listar_dispositivos_proceso()
    return new_notificacion

@router.get("/buscar_por_imei_proceso/", response_description="Datos buscados por imei en la coleccion de proceso.")
async def buscar_por_imei_proceso_ok(imei:str):
    new_notificacion = await buscar_por_imei_proceso(imei)
    return new_notificacion

@router.post("/editar_dispositivo_aprobado_id/", response_description="Datos agregados a la base de datos.")
async def editar_dispositivo_aprobado_id_ok(id:str,imei:str):
    print("id desde ruta")
    print("imei desde ruta")
    new_notificacion = await editar_dispositivo_aprobado_id(id,imei)
    return new_notificacion
@router.post("/eliminar_dispositivo_aprobado_id/", response_description="Datos agregados a la base de datos.")
async def eliminar_dispositivo_aprobado_id_ok(id:str):
    print("id desde ruta")
    new_notificacion = await eliminar_dispositivo_aprobado_id(id)
    return new_notificacion


@router.get("/buscar_datos_madurador_rango/", response_description="Datos buscados por rango de fechas en la coleccion de MADURADOR_imei.")
async def buscar_datos_madurador_rango_ok(imei:str,fecha_inicio:str=None,fecha_fin:str=None):
    print("imei desde ruta")
    print("fecha_inicio desde ruta")
    print("fecha_fin desde ruta")
    new_notificacion = await buscar_datos_madurador_rango(imei,fecha_inicio,fecha_fin)
    return new_notificacion
@router.get("/PreTermoking/", response_description="Procesa telemetría y actualiza colección proceso_madurador.")
async def pre_termoking(wait: int = Query(0, ge=0, le=1)):
    async def _run(_job_id: str):
        return await Procesar_Madurador_Miami()

    if wait:
        return await run_job(tipo="madurador_pre", domain="madurador_pre", coro_factory=_run)
    return await spawn_job(tipo="madurador_pre", domain="madurador_pre", coro_factory=_run)

@router.get("/PreTermoking_tk/", response_description="Procesa telemetría y actualiza colección proceso_madurador_tk.")
async def pre_termoking_tk(wait: int = Query(0, ge=0, le=1)):
    async def _run(_job_id: str):
        return await Procesar_Madurador_Miami_tk()

    if wait:
        return await run_job(tipo="madurador_pre_tk", domain="madurador_pre_tk", coro_factory=_run)
    return await spawn_job(tipo="madurador_pre_tk", domain="madurador_pre_tk", coro_factory=_run)

@router.get(
    "/PreTermoking_ok/",
    response_description="Misma lógica que PreTermoking pero persiste en proceso_madurador_ok (vista datos_dispositivos).",
)
async def pre_termoking_ok(wait: int = Query(0, ge=0, le=1)):
    async def _run(_job_id: str):
        return await Procesar_Madurador_Miami_ok()

    if wait:
        return await run_job(tipo="madurador_pre_ok", domain="madurador_pre_ok", coro_factory=_run)
    return await spawn_job(tipo="madurador_pre_ok", domain="madurador_pre_ok", coro_factory=_run)
@router.get("/pre_proceso_genset/", response_description="Datos agregados a la base de datos.")
async def pre_proceso_genset_ok():
    print("pre proceso genset desde ruta")
    new_notificacion = await pre_proceso_genset()
    return new_notificacion


@router.post(
    "/etileno/sp_etileno/",
    response_description="Actualiza sp_etileno e historial_sp_etileno en proceso_madurador; registra la acción.",
)
async def etileno_sp_etileno(imei: str, valor: float):
    return await actualizar_sp_etileno_por_imei(imei, valor)


@router.post(
    "/etileno/proceso/",
    response_description="Actualiza el tipo de proceso (Manual, automatico, homogenizacion, ventilacion maduracion).",
)
async def etileno_proceso(imei: str, proceso: str):
    return await actualizar_proceso_tipo_por_imei(imei, proceso)


@router.post(
    "/etileno/id_proceso/",
    response_description="Actualiza id_proceso en proceso_madurador.",
)
async def etileno_id_proceso(imei: str, id_proceso: int):
    return await actualizar_id_proceso_por_imei(imei, id_proceso)


@router.get(
    "/etileno/acciones/",
    response_description="Lista acciones de etileno (opcional: filtrar por imei).",
)
async def etileno_listar_acciones(imei: str = None):
    return await listar_acciones_etileno(imei)