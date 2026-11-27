from typing import Optional,List
from datetime import  datetime
from pydantic import BaseModel, Field

class TestSchema(BaseModel):
    i :str = Field(...)
    d0: Optional[str] | None =None
    d1: Optional[str] | None =None
    estado: Optional[int] | None =1
    class Config:
        json_schema_extra = {
            "example": {
                "i":"aqui av el IMEI",
                "d0": "Aqui va los datos d de los sensores",
                "d1": "Aqui va los datos d1 de los sensores",
                "estado": 1            }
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

