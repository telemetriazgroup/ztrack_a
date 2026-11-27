from fastapi import APIRouter, Body
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

#aqui pedimos las funciones que incluyen nuestro CRUD
from apiok.functions.test import (
    test_conexion,
    test_guardar,
    test_ver,
    test_mongo,
)
#Aqui importamos el modelo necesario para la clase 
from apiok.models.test import (
    ErrorResponseModel,
    ResponseModel,
    TestSchema,
)
router = APIRouter()

@router.post("/", response_description="Datos agregados a la base de datos.")
async def add_test(datos: TestSchema = Body(...)):
    datos = jsonable_encoder(datos)   
    new_notificacion = await test_guardar(datos)
    return new_notificacion

@router.get("/ver/{imei}", response_description="Datos recuperados")
async def ver_test(imei:str):
    notificacions = await test_ver(imei)
    if notificacions:
        return ResponseModel(notificacions, "Datos  recuperados exitosamente.")
    return ResponseModel(notificacions, "Lista vacía devuelta")

@router.get("/listar/", response_description="Datos recuperados")
async def listar_test():
    notificacions = await test_conexion()
    if notificacions:
        return ResponseModel(notificacions, "Datos  recuperados exitosamente.")
    return ResponseModel(notificacions, "Lista vacía devuelta")

@router.get("/test/", response_description="Datos recuperados")
async def test_test():
    notificacions = await test_mongo()
    if notificacions:
        return ResponseModel(notificacions, "Datos  recuperados exitosamente.")
    return ResponseModel(notificacions, "Lista vacía devuelta")

