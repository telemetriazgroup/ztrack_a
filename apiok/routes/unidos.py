from enum import Enum
from typing import Optional

from fastapi import APIRouter, Body, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from apiok.functions.unidos import (
    agregar_dispositivo_aprobado,
    editar_dispositivo_aprobado_id,
    eliminar_dispositivo_aprobado_id,
    listar_dispositivos_aprobados,
    Procesar_Unidos_Miami,
    agregar_grupo_tunel,
    agregar_imei_grupo_tunel,
    leer_grupo_tunel,
    leer_todos_grupos_tunel,
    eliminar_imei_grupo_tunel,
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





@router.post("/agregar_dispositivo_aprobado/", response_description="Datos agregados a la base de datos.")
async def agregar_dispositivo_aprobado_ok(imei:str):
    print("imei desde ruta")
    new_notificacion = await agregar_dispositivo_aprobado(imei)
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
@router.get("/listar_dispositivos_aprobados/", response_description="Datos listados de los dispositivos aprobados.")
async def listar_dispositivos_aprobados_ok():
    print("listar dispositivos aprobados desde ruta")
    new_notificacion = await listar_dispositivos_aprobados()
    return new_notificacion

@router.get("/procesar_unidos_miami/", response_description="Datos agregados a la base de datos.")
async def procesar_unidos_miami_ok():
    print("procesar unidos miami desde ruta")
    new_notificacion = await Procesar_Unidos_Miami()
    return new_notificacion

@router.post("/agregar_grupo_tunel/", response_description="Datos agregados a la base de datos.")
async def agregar_grupo_tunel_ok(grupo:str):
    print("agregar grupo tunel desde ruta")
    new_notificacion = await agregar_grupo_tunel(grupo)
    return new_notificacion
@router.post("/agregar_imei_grupo_tunel/", response_description="Datos agregados a la base de datos.")
async def agregar_imei_grupo_tunel_ok(grupo:str,imei:str):
    print("agregar imei grupo tunel desde ruta")
    new_notificacion = await agregar_imei_grupo_tunel(grupo,imei)
    return new_notificacion
@router.get("/leer_grupo_tunel/", response_description="Datos leidos de la base de datos.")
async def leer_grupo_tunel_ok(grupo:str):
    print("leer grupo tunel desde ruta")
    new_notificacion = await leer_grupo_tunel(grupo)
    return new_notificacion
@router.get("/leer_todos_grupos_tunel/", response_description="Datos leidos de la base de datos.")
async def leer_todos_grupos_tunel_ok():
    print("leer todos grupos tunel desde ruta")
    new_notificacion = await leer_todos_grupos_tunel()
    return new_notificacion
@router.post("/eliminar_imei_grupo_tunel/", response_description="Datos eliminados de la base de datos.")
async def eliminar_imei_grupo_tunel_ok(grupo:str,imei:str):
    print("eliminar imei grupo tunel desde ruta")
    new_notificacion = await eliminar_imei_grupo_tunel(grupo,imei)
    return new_notificacion