from fastapi import APIRouter, Body
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from apiok.ingest_guard import reject_ingest
#aqui pedimos las funciones que incluyen nuestro CRUD
from apiok.functions.datos import (
    Guardar_Datos,
    retrieve_datos,
    validar_comando,
)
#Aqui importamos el modelo necesario para la clase 
from apiok.models.datos import (
    ErrorResponseModel,
    ResponseModel,
    DatosSchema,
)
router = APIRouter()

@router.post("/", response_description="Ingesta deshabilitada en :9051 — usar :9050.")
async def add_data(datos: DatosSchema = Body(...)):
    reject_ingest()

@router.get("/{imei}", response_description="Datos recuperados")
async def get_notificacions(imei:str):
    notificacions = await retrieve_datos(imei)
    if notificacions:
        return ResponseModel(notificacions, "Datos  recuperados exitosamente.")
    return ResponseModel(notificacions, "Lista vacía devuelta")

@router.get("/validarComando/", response_description="Datos recuperados")
async def validar_comando_ok():
    notificacions = await validar_comando()
    if notificacions:
        return ResponseModel(notificacions, "Datos  recuperados exitosamente.")
    return ResponseModel(notificacions, "Lista vacía devuelta")

