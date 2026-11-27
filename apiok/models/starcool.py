from typing import Optional,List
from datetime import  datetime
from pydantic import BaseModel, Field



class ComandoSchema(BaseModel):
    imei :str = Field(...)
    estado : Optional[int] |None =1
    fecha_creacion : Optional[datetime] |None = datetime.now()
    fecha_ejecucion : Optional[datetime] |None =None
    comando : str = Field(...)
    dispositivo : Optional[str] |None = "FAIL"
    evento : Optional[str] |None = "SIN REGISTRO "
    user :Optional[str] |None ="default"
    receta : Optional[str] |None ="sin receta"
    tipo : Optional[int] |None =0
    status : Optional[int] |None =1
    dato : Optional[float] | None =None
    id : Optional[int] |None =0



    class Config:
        json_schema_extra = {
            "example": {
                "imei":"test01",
                "estado": 1,
                "fecha_creacion": "2024-08-17T14:43:11",
                "comando": "Trama_Readout(3)",
                "dispositivo": "ZGRU1234567"

            }
        }



class StarcoolSchema(BaseModel):
    i :str = Field(...)
    ip: Optional[str] | None =None
    c: Optional[str] | None =None
    d00: Optional[str] | None =None
    d01: Optional[str] | None =None
    d02: Optional[str] | None =None
    d03: Optional[str] | None =None
    d04: Optional[str] | None =None
    d05: Optional[str] | None =None
    d06: Optional[str] | None =None
    d07: Optional[str] | None =None
    d08: Optional[str] | None =None
    d08: Optional[str] | None =None
    gps: Optional[str] | None =None
    val : Optional[str] | None =None
    rs: Optional[str] | None =None
    r: Optional[str] | None =None
    estado: Optional[int] | None =1
    class Config:
        json_schema_extra = {
            "example": {
                "i":"aqui av el IMEI",
                "ip":"aqui e dato del ip y la intensidad de la señal",
                "c":"aqui el codigo del equipo",
                "d00": "Aqui va los datos d de los sensores Starcool",
                "d01": "Aqui va los datos d1 de los sensores Starcool",
                "d02": "Aqui va los datos d2 de los sensores Starcool",
                "d03": "Aqui va los datos d3 de los sensores Starcool",
                "d04": "Aqui va los datos d4 de los sensores Starcool",
                "d05": "Aqui va los datos d de los sensores Starcool",
                "d06": "Aqui va los datos d1 de los sensores Starcool",
                "d07": "Aqui va los datos d2 de los sensores Starcool",
                "d08": "Aqui va los datos d3 de los sensores Starcool",

                "gps": "Aqui va el GPS",
                "r": "Aqui va lel resultado de los comandos",
                "rs": "Aqui va las respuestas  de los comandos",
                "val": "Aqui va los valores de los sensores",

                "estado": None,
            }
        }
    

class BusquedaSchema(BaseModel):
    imei :str = Field(...)
    fecha_inicio: Optional[str] | None="0"
    fecha_fin: Optional[str] | None ="0"
    class Config:
        json_schema_extra = {
            "example": {
                "imei":"867858039011138",
                "fecha_inicio":None,
                "fecha_fin":None
            }
        }


class ProcesoStarcoolSchema(BaseModel):
    """Parámetros opcionales de la ronda batch; los IMEI vienen de S_dispositivos_{MM}_{YYYY}."""
    start_date: Optional[str] | None = "0"
    end_date: Optional[str] | None = "0"
    limit: Optional[int] | None = 100
    debug: Optional[int] | None = 0

    class Config:
        json_schema_extra = {
            "example": {
                "limit": 100,
                "start_date": "0",
                "end_date": "0",
                "debug": 0,
            }
        }


class BusquedaGeneral(BaseModel):
    imei :str = Field(...)
    start_date: Optional[str] | None="0"
    end_date: Optional[str] | None ="0"
    limit: Optional[int] | None =100
    class Config:
        json_schema_extra = {
            "example": {
                "imei":"867858039011138",
                "limit":100,
                "start_date":None,
                "end_date":None
            }
        }

class BusquedaSchema_proceso(BaseModel):
    #%d-%m-%Y_%H-%M-%S"
    fecha_inicio: Optional[str] | None="0"
    fecha_fin: Optional[str] | None ="0"
    limit: Optional[int] | None =100

    class Config:
        json_schema_extra = {
            "example": {
                "fecha_inicio":"10-08-2025_00-00-00",
                "fecha_fin":"05-09-2025_23-59-59",
            }
        }


    
#respuesta cuando todo esta bien
def ResponseModel(data, message):
    return {
        "data": data,
        "code": 200,
        "message": message,
    }

#respuesta cuando algo sale mal 
def ErrorResponseModel(error, code, message):
    return {"error": error, "code": code, "message": message}

