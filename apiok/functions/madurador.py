import json
from apiok.database import collection 
from bson import regex
from datetime import datetime, timedelta, timezone
import requests
import random
from bson import ObjectId

from typing import Any, Dict, List, Optional, Tuple
from statistics import median
from apiok.functions.ProcesadorDatosChart import ProcesadorDatosChart
from apiok.functions.historico_tk import apply_state_updates
from apiok.functions.genset_conver import procesar_genset
from apiok.functions.seguimiento_madurador_tk import (
    actualizar_seguimiento,
    merge_proceso_estado,
    aplicar_sp_etileno_y_historial,
)

from apiok.functions.decodificador_tk import Procesar_Madurador_V1, proceso_general_termo_king, estructura_termoking, detectar_errores, proceso_general_termo_king_tk


async def pre_proceso_genset():
    texto_json = "DE020000,71030000,FF0,574,2D1,204,D3,FB4,0,0,4,0,0,3,332,1004,205,8B,2D2,60D"
    pre_proceso =  procesar_genset(texto_json)
    return pre_proceso

# Datos procesados están en GMT-5; usamos este offset para online/wait/offline
GMT5 = timezone(timedelta(hours=-5))

def bd_gene(imei):
    fet =datetime.now()
    part = fet.strftime('_%m_%Y') 
    colect ="TUNEL_"+imei+part
    return colect

def bd_gene_tk(imei):
    fet =datetime.now()
    part = fet.strftime('_%m_%Y')
    colect ="TK_"+imei+part
    return colect

def bd_gene_madurador(imei):
    fet =datetime.now()
    colect ="MADURADOR_"+imei
    return colect

# ---------------------------------------------------------------------------
# Formato de respuesta: datos_dispositivos.json (array de documentos de proceso)
# ---------------------------------------------------------------------------

UTC = timezone.utc


def _datetime_a_iso_z(dt: datetime) -> str:
    d = dt
    if d.tzinfo is None:
        d = d.replace(tzinfo=UTC)
    s = d.astimezone(UTC).isoformat()
    if s.endswith("+00:00"):
        s = s[:-6] + "Z"
    return s


def _valor_json_datos_dispositivos(v: Any, key_path: Tuple[str, ...]) -> Any:
    if isinstance(v, ObjectId):
        return str(v)
    if isinstance(v, datetime):
        z = _datetime_a_iso_z(v)
        if len(key_path) >= 2 and key_path[-2] == "ultimo_dato" and key_path[-1] == "fecha":
            return {"$date": z}
        return z
    if isinstance(v, dict):
        return {k: _valor_json_datos_dispositivos(x, key_path + (k,)) for k, x in v.items()}
    if isinstance(v, list):
        return [_valor_json_datos_dispositivos(x, key_path) for x in v]
    return v


def serializar_documento_datos_dispositivos(doc: dict) -> dict:
    """Alinea fechas/ ObjectId a la forma de datos_dispositivos.json (ISO Z y $date en ultimo_dato.fecha)."""
    limpio = {k: v for k, v in doc.items() if k not in ("_id", "vista_dispositivo")}
    return _valor_json_datos_dispositivos(limpio, ())


def ultimo_dato_formato_proceso(resultado_trama: dict) -> dict:
    """
    `ultimo_dato` como en datos_dispositivos: salida de estructura_termoking
    (lecturas_erradas, sensores, campo_*, fecha, etc.).
    """
    trama = dict(resultado_trama)
    if "conjunto" not in trama:
        trama["conjunto"] = []
    try:
        return estructura_termoking(trama)
    except Exception:
        return trama


#funcion para agregar dispositivo a coleccion de aprobados
async def agregar_dispositivo_aprobado(imei:str):

    aprobados_madurador = collection(bd_gene_madurador("aprobados"))
    #antes de insertar validar si ya existe el dispositivo en la coleccion
    dispositivo_encontrado = await aprobados_madurador.find_one({"imei":imei},{"_id":0})
    if dispositivo_encontrado:
        return {"message":"Dispositivo ya existe en la coleccion de aprobados"}
    await aprobados_madurador.insert_one({"imei":imei,"fecha":datetime.now(),"estado":1})
 
    return {"message":"Dispositivo agregado a la coleccion de aprobados"}
#editar dispositivo en la coleccion de aprobados editar el  imei  , para editar imei se debe saber cual editar atrves del _id
async def editar_dispositivo_aprobado_id(id:str,imei:str):
    aprobados_madurador = collection(bd_gene_madurador("aprobados"))
    #tener en cuenta que _id es un ObjectId
    dispositivo_encontrado = await aprobados_madurador.find_one({"_id":ObjectId(id)},{"_id":0})
    if dispositivo_encontrado:
        #return {"message":"Dispositivo ya existe en la coleccion de aprobados"}
        await aprobados_madurador.update_one({"_id":ObjectId(id)},{"$set":{"imei":imei}})
    return {"message":"Dispositivo editado en la coleccion de aprobados"}


#eliminar logicamente dispositivo en la coleccion de aprobados poniendo estado a 0 
async def eliminar_dispositivo_aprobado_id(id:str):
    aprobados_madurador = collection(bd_gene_madurador("aprobados"))
    dispositivo_encontrado = await aprobados_madurador.find_one({"_id":ObjectId(id)},{"_id":0})
    if dispositivo_encontrado:
        return {"message":"Dispositivo ya existe en la coleccion de aprobados"}
    await aprobados_madurador.update_one({"_id":id},{"$set":{"estado":0}})
    return {"message":"Dispositivo eliminado logicamente en la coleccion de aprobados"}

#listar dispositivos en la coleccion de aprobados
async def listar_dispositivos_aprobados():
    aprobados_madurador = collection(bd_gene_madurador("aprobados"))
    list_dispositivos = []
    async for dispositivo in aprobados_madurador.find({},{"_id":0}):
        list_dispositivos.append(dispositivo)
    return list_dispositivos

#listar dispositivos en la coleccion de proceso
async def listar_dispositivos_proceso():
    proceso_madurador = collection(bd_gene("proceso_madurador"))
    list_dispositivos = []
    #contar la cantidad de dispositivos en la coleccion de proceso
    cantidad_dispositivos = await proceso_madurador.count_documents({})
    print("Cantidad de dispositivos en la coleccion de proceso")
    print(cantidad_dispositivos)
    if cantidad_dispositivos > 0:
        async for dispositivo in proceso_madurador.find({},{"_id":0,"ultimo_dato._id":0}):
            print(dispositivo)
            list_dispositivos.append(dispositivo)
        return list_dispositivos
    else:
        return {"message":"No hay dispositivos en la coleccion de proceso"}
 
 

#buscar por imei en la coleccion de proceso
async def buscar_por_imei_proceso(imei:str):
    proceso_madurador = collection(bd_gene("proceso_madurador"))
    dispositivo = await proceso_madurador.find_one({"imei":imei},{"_id":0,"ultimo_dato._id":0})
    if dispositivo:
        return dispositivo
    else:
        return {"message":"Dispositivo no encontrado en la coleccion de proceso"}

async def Procesar_Madurador_Miami():
    """
    PreTermoking (Túnel) — lógica de transformación idéntica a apiztrackok:
    raw TUNEL_{imei}_{MM_YYYY} → proceso_general_termo_king(d01/d02)
    → histórico MADURADOR_{imei} con estructura_termoking
    → proceso TUNEL_proceso_madurador_{MM_YYYY}.ultimo_dato = resultado_json (crudo)
    Actualización vs original: await en Motor + return resumen para worker.
    """
    #buscar en coleccion dispositivo a procesar ZGRUMAD00000001
    #CONSULTAR COLECCION DE DISPOSITIVOS APROBADOS PARA MADURADOR
    aprobados_madurador = collection(bd_gene_madurador("aprobados"))
    #capturar fecha gmt-5
    fecha_actual = datetime.now(GMT5)
    ultimo_dispositivo = None
    procesados = 0
    async for dispositivo in aprobados_madurador.find({"estado":1},{"_id":0}):
        ultimo_dispositivo = dispositivo
        procesados += 1

        nombre_coleccion_dispositivo = bd_gene("dispositivos")
        data_general_collection = collection(nombre_coleccion_dispositivo)
        #buscar si existe el dispositivo en la coleccion de dispositivos
        dispositivo_encontrado = await data_general_collection.find_one({"imei":dispositivo['imei']},{"_id":0})
        if dispositivo_encontrado:
            print("Dispositivo encontrado en la coleccion de dispositivos TUNEL**")
            print(dispositivo_encontrado['imei'])
            base = bd_gene("proceso_madurador")
            print("base")
            print(base)
            proceso_collection = collection(base)
            #buscar si existe el proceso en la coleccion de proceso
            proceso_encontrado = await proceso_collection.find_one({"imei":dispositivo['imei']},{"_id":0})
            print("proceso_encontrado")
            print(proceso_encontrado)
            #procesar todo los datos del dispositivo
            #buscar todo los datos
            nombre_coleccion_datos = bd_gene(dispositivo['imei'])
            print("nombre_coleccion_datos")
            print(nombre_coleccion_datos)
            dispositivo_datos = collection(nombre_coleccion_datos)
            coleccion_transformado = collection(bd_gene_madurador(dispositivo['imei']))

            if proceso_encontrado:
                #procesar todo los datos del dispositivo encontrado
                print("Proceso encontrado en la coleccion de proceso")
                print(proceso_encontrado['imei'])
                #validar si existe el campo hasta
                if 'hasta' not in proceso_encontrado:
                    proceso_encontrado['hasta'] = None
                fecha_hasta = proceso_encontrado['hasta']
                #buscar datos mayores a la fecha de hasta

                busqueda_ok = {"i":dispositivo['imei'],"fecha": {"$gt": fecha_hasta}}
                print("busqueda_ok")
                print(busqueda_ok)
                cantidad_datos = await dispositivo_datos.count_documents(busqueda_ok)
                print("Cantidad de datos a procesar")
                print(cantidad_datos)
                if cantidad_datos > 0:
                    async for dato in dispositivo_datos.find(busqueda_ok,{"_id":0}).sort({"fecha":1}).limit(50):
                        fecha_hasta = dato['fecha']

                        print(dato)
                        resultado_json = proceso_general_termo_king(dato)
                        print("**********los resultados de la trasformacion")
                        print(resultado_json)
                        await coleccion_transformado.insert_one(estructura_termoking(resultado_json))
                        #TUNEL_proceso_madurador_04_2026
                        # apply_state_updates apply_state_updates
                        cerveza = await apply_state_updates(proceso_collection, dispositivo['imei'], resultado_json)
                        print("cerveza")
                        print(cerveza)

                    print("----modificando proceso--")
                    #actualizar campos de hasta ,ultimo_dato
                    #los campos decerveza añadir
                    json_datos = {"hasta":fecha_hasta,"ultimo_dato":resultado_json}
                    json_datos.update(cerveza)
                    print("json_datos")
                    print(json_datos)
                    await proceso_collection.update_one({"imei":dispositivo['imei']},{"$set":json_datos})

                #ya fecha actual

            else:

                fecha_inicio = None
                fecha_hasta = None
                #contar la cantidad de datos
                cantidad_datos = await dispositivo_datos.count_documents({})
                print("Cantidad de datos a procesar")
                print(cantidad_datos)
                if cantidad_datos > 0:
                    async for dato in dispositivo_datos.find({},{"_id":0}).limit(500):
                        #el primer valor de de dato['fecha'] es la fecha_inicio y el ultimo dato es  fecha_hasta
                        if fecha_inicio is None:
                            fecha_inicio = dato['fecha']  # solo se asigna la primera vez
                        fecha_hasta = dato['fecha']
                        print("datos encontrados")
                        print(dato)
                        resultado_json = proceso_general_termo_king(dato)
                        print("**********los resultados de la trasformacion")
                        print(resultado_json)
                        #guardar
                        await coleccion_transformado.insert_one(estructura_termoking(resultado_json))
                        cerveza = await apply_state_updates(proceso_collection, dispositivo['imei'], resultado_json)
                        print("cerveza")
                        print(cerveza)
                    print("----jewjewje--")
                    data_json={
                        "imei":dispositivo['imei'],
                        "estado":1,
                        "fecha_procesada":fecha_actual,
                        "fecha_inicio":fecha_inicio,
                        "ultimo_dato":resultado_json,
                        "hasta":fecha_hasta
                    }
                    #añadir los campos de cerveza a data_json
                    data_json.update(cerveza)
                    print("data_json actualizado")
                    print(data_json)
                    print("data_json")
                    print(data_json)
                    #guardar data_json en proeso_collection
                    await proceso_collection.insert_one(data_json)
                else:
                    print("No hay datos a procesar")

        else:
            print("Dispositivo no encontrado en la coleccion de dispositivos")
            print(dispositivo['imei'])
            #return {"message":"Dispositivo no encontrado en la coleccion de dispositivos"}

    return {
        "status": "ok",
        "procesados": procesados,
        "ultimo": ultimo_dispositivo,
        "mensaje": "Sin dispositivos aprobados" if procesados == 0 else "Proceso madurador completado",
    }





async def Procesar_Madurador_Miami_tk():
    """
    PreTermoking_tk (TermoKing) — lógica de transformación idéntica a apiztrackok:
    raw TK_{imei}_{MM_YYYY} → proceso_general_termo_king_tk(d1/d2) [salvo IMEI especial]
    → histórico MADURADOR_{imei} con estructura_termoking
    → proceso TUNEL_proceso_madurador_{MM_YYYY}:
         update: ultimo_dato = estructura_termoking(resultado)
         insert: ultimo_dato = resultado_json (crudo)  ← igual que original
    Actualización vs original: await en Motor + return resumen para worker.
    """
    #buscar en coleccion dispositivo a procesar ZGRUMAD00000001
    #CONSULTAR COLECCION DE DISPOSITIVOS APROBADOS PARA MADURADOR
    aprobados_madurador = collection(bd_gene_madurador("aprobados"))
    #capturar fecha gmt-5
    fecha_actual = datetime.now(GMT5)
    ultimo_dispositivo = None
    procesados = 0
    async for dispositivo in aprobados_madurador.find({"estado":1},{"_id":0}):
        ultimo_dispositivo = dispositivo
        procesados += 1

        nombre_coleccion_dispositivo = bd_gene_tk("dispositivos")
        data_general_collection = collection(nombre_coleccion_dispositivo)
        #buscar si existe el dispositivo en la coleccion de dispositivos
        dispositivo_encontrado = await data_general_collection.find_one({"imei":dispositivo['imei']},{"_id":0})
        if dispositivo_encontrado:
            print("Dispositivo encontrado en la coleccion de dispositivos TK **")
            print(dispositivo_encontrado['imei'])
            base = bd_gene("proceso_madurador")
            print("base")
            print(base)
            proceso_collection = collection(base)
            #buscar si existe el proceso en la coleccion de proceso
            proceso_encontrado = await proceso_collection.find_one({"imei":dispositivo['imei']},{"_id":0})
            print("proceso_encontrado")
            print(proceso_encontrado)
            #procesar todo los datos del dispositivo
            #buscar todo los datos
            nombre_coleccion_datos = bd_gene_tk(dispositivo['imei'])
            print("nombre_coleccion_datos")
            print(nombre_coleccion_datos)
            dispositivo_datos = collection(nombre_coleccion_datos)
            coleccion_transformado = collection(bd_gene_madurador(dispositivo['imei']))

            if proceso_encontrado:
                #procesar todo los datos del dispositivo encontrado
                print("Proceso encontrado en la coleccion de proceso")
                print(proceso_encontrado['imei'])
                #validar si existe el campo hasta
                if 'hasta' not in proceso_encontrado:
                    proceso_encontrado['hasta'] = None
                fecha_hasta = proceso_encontrado['hasta']
                #buscar datos mayores a la fecha de hasta

                busqueda_ok = {"i":dispositivo['imei'],"fecha": {"$gt": fecha_hasta}}
                print("busqueda_ok")
                print(busqueda_ok)
                cantidad_datos = await dispositivo_datos.count_documents(busqueda_ok)
                print("Cantidad de datos a procesar")
                print(cantidad_datos)
                if cantidad_datos > 0:
                    acum = dict(proceso_encontrado)
                    merged_seguimiento: Dict[str, Any] = {}
                    validar_estructura: Any = None
                    resultado_json: Any = None
                    async for dato in dispositivo_datos.find(busqueda_ok,{"_id":0}).sort({"fecha":1}).limit(50):
                        fecha_hasta = dato['fecha']
                        print("···················")
                        print(dato)
                        print("jajaja->desde aqui ")
                        if dispositivo['imei'] == "866262035641322":
                            resultado_json = proceso_general_termo_king(dato)
                        else:
                            resultado_json = proceso_general_termo_king_tk(dato)
                        #resultado_json = proceso_general_termo_king(dato)

                        print("**********los resultados de la trasformacion")
                        print(resultado_json)
                        validar_estructura = estructura_termoking(resultado_json)
                        print("validar_estructura")
                        print(validar_estructura)

                        await coleccion_transformado.insert_one(validar_estructura)
                        #TUNEL_proceso_madurador_04_2026
                        upd = await actualizar_seguimiento(
                            proceso_collection,
                            dispositivo['imei'],
                            resultado_json,
                            existing=acum,
                        )
                        merge_proceso_estado(acum, upd)
                        merged_seguimiento.update(upd)
                        print("seguimiento_madurador", upd)

                    print("----modificando proceso--")
                    json_datos: Dict[str, Any] = {
                        "hasta": fecha_hasta,
                        "ultimo_dato": validar_estructura
                        if validar_estructura is not None
                        else resultado_json,
                    }
                    json_datos.update(merged_seguimiento)
                    print("json_datos")
                    print(json_datos)
                    await proceso_collection.update_one(
                        {"imei": dispositivo['imei']}, {"$set": json_datos}
                    )

                #ya fecha actual

            else:

                fecha_inicio = None
                fecha_hasta = None
                #contar la cantidad de datos
                cantidad_datos = await dispositivo_datos.count_documents({})
                print("Cantidad de datos a procesar")
                print(cantidad_datos)
                if cantidad_datos > 0:
                    async for dato in dispositivo_datos.find({},{"_id":0}).limit(50):
                        #el primer valor de de dato['fecha'] es la fecha_inicio y el ultimo dato es  fecha_hasta
                        if fecha_inicio is None:
                            fecha_inicio = dato['fecha']  # solo se asigna la primera vez
                        fecha_hasta = dato['fecha']
                        print("datos encontrados")
                        print(dato)
                        #resultado_json = proceso_general_termo_king(dato)
                        if dispositivo['imei'] == "866262035641322":
                            resultado_json = proceso_general_termo_king(dato)
                        else:
                            resultado_json = proceso_general_termo_king_tk(dato)

                        print("**********los resultados de la trasformacion")
                        print(resultado_json)
                        #guardar
                        await coleccion_transformado.insert_one(estructura_termoking(resultado_json))
                        cerveza = await apply_state_updates(proceso_collection, dispositivo['imei'], resultado_json)
                        print("cerveza")
                        print(cerveza)
                    print("----jewjewje--")
                    data_json={
                        "imei":dispositivo['imei'],
                        "estado":1,
                        "fecha_procesada":fecha_actual,
                        "fecha_inicio":fecha_inicio,
                        "ultimo_dato":resultado_json,
                        "hasta":fecha_hasta
                    }
                    #añadir los campos de cerveza a data_json
                    data_json.update(cerveza)
                    print("data_json actualizado")
                    print(data_json)
                    print("data_json")
                    print(data_json)
                    #guardar data_json en proeso_collection
                    await proceso_collection.insert_one(data_json)
                else:
                    print("No hay datos a procesar")

        else:
            print("Dispositivo no encontrado en la coleccion de dispositivos")
            print(dispositivo['imei'])
            #return {"message":"Dispositivo no encontrado en la coleccion de dispositivos"}

    return {
        "status": "ok",
        "procesados": procesados,
        "ultimo": ultimo_dispositivo,
        "mensaje": "Sin dispositivos aprobados" if procesados == 0 else "Proceso madurador_tk completado",
    }


async def _identificador_proceso_madre(imei: str) -> Optional[str]:
    ref = await collection(bd_gene("proceso_madurador")).find_one(
        {"imei": imei}, {"identificador": 1, "_id": 0}
    )
    if not ref or ref.get("identificador") is None:
        return None
    return str(ref["identificador"])


async def Procesar_Madurador_Miami_ok():
    """
    Misma lógica que Procesar_Madurador_Miami, pero:
    - Colección: bd_gene('proceso_madurador_ok')
    - `ultimo_dato` = salida estructura_termoking (misma forma que datos_dispositivos.json)
    - apply_state_updates sobre esa colección; identificador copiado desde proceso_madurador
    """
    aprobados_madurador = collection(bd_gene_madurador("aprobados"))
    fecha_actual = datetime.now(GMT5)
    base_ok = bd_gene("proceso_madurador_ok")
    proceso_collection_ok = collection(base_ok)
    print("Miami_ok ->", base_ok)
    ultimo_dispositivo = None
    procesados = 0

    async for dispositivo in aprobados_madurador.find({"estado": 1}, {"_id": 0}):
        ultimo_dispositivo = dispositivo
        procesados += 1
        nombre_coleccion_dispositivo = bd_gene("dispositivos")
        data_general_collection = collection(nombre_coleccion_dispositivo)
        dispositivo_encontrado = await data_general_collection.find_one(
            {"imei": dispositivo["imei"]}, {"_id": 0}
        )
        if not dispositivo_encontrado:
            print("Miami_ok: no en dispositivos", dispositivo.get("imei"))
            continue

        proceso_encontrado = await proceso_collection_ok.find_one(
            {"imei": dispositivo["imei"]}, {"_id": 0}
        )
        nombre_coleccion_datos = bd_gene(dispositivo["imei"])
        dispositivo_datos = collection(nombre_coleccion_datos)
        coleccion_transformado = collection(bd_gene_madurador(dispositivo["imei"]))

        if proceso_encontrado:
            if "hasta" not in proceso_encontrado:
                proceso_encontrado["hasta"] = None
            fecha_hasta = proceso_encontrado["hasta"]
            busqueda_ok = {"i": dispositivo["imei"], "fecha": {"$gt": fecha_hasta}}
            cantidad_datos = await dispositivo_datos.count_documents(busqueda_ok)
            if cantidad_datos > 0:
                async for dato in dispositivo_datos.find(busqueda_ok, {"_id": 0}).sort(
                    {"fecha": 1}
                ).limit(50):
                    fecha_hasta = dato["fecha"]
                    resultado_json = proceso_general_termo_king(dato)
                    cuerpo = ultimo_dato_formato_proceso(resultado_json)
                    await coleccion_transformado.insert_one(cuerpo)
                    cerveza = await apply_state_updates(
                        proceso_collection_ok, dispositivo["imei"], cuerpo
                    )
                ident = await _identificador_proceso_madre(dispositivo["imei"])
                json_datos: Dict[str, Any] = {
                    "hasta": fecha_hasta,
                    "ultimo_dato": cuerpo,
                    "identificador": ident,
                }
                json_datos.update(cerveza)
                await proceso_collection_ok.update_one(
                    {"imei": dispositivo["imei"]}, {"$set": json_datos}
                )
        else:
            fecha_inicio = None
            fecha_hasta = None
            cantidad_datos = await dispositivo_datos.count_documents({})
            if cantidad_datos > 0:
                async for dato in dispositivo_datos.find({}, {"_id": 0}).limit(50):
                    if fecha_inicio is None:
                        fecha_inicio = dato["fecha"]
                    fecha_hasta = dato["fecha"]
                    resultado_json = proceso_general_termo_king(dato)
                    cuerpo = ultimo_dato_formato_proceso(resultado_json)
                    await coleccion_transformado.insert_one(cuerpo)
                    cerveza = await apply_state_updates(
                        proceso_collection_ok, dispositivo["imei"], cuerpo
                    )
                ident = await _identificador_proceso_madre(dispositivo["imei"])
                data_json: Dict[str, Any] = {
                    "imei": dispositivo["imei"],
                    "estado": 1,
                    "fecha_procesada": fecha_actual,
                    "fecha_inicio": fecha_inicio,
                    "ultimo_dato": cuerpo,
                    "hasta": fecha_hasta,
                    "identificador": ident,
                }
                data_json.update(cerveza)
                await proceso_collection_ok.insert_one(data_json)

    return {
        "status": "ok",
        "procesados": procesados,
        "ultimo": ultimo_dispositivo,
        "mensaje": "Sin dispositivos aprobados" if procesados == 0 else "Proceso madurador_ok completado",
    }


async def listar_dispositivos_proceso_identificador_empresa_ok(
    identificador: str,
) -> List[dict]:
    """
    Misma forma que datos_dispositivos.json: **array** de documentos (imei, estado, ultimo_dato, hasta,
    historiales, alarmas, apply_state, identificador, etc.).
    """
    col = collection(bd_gene("proceso_madurador_ok"))
    ident_s = str(identificador)
    out: List[dict] = []
    async for doc in col.find({"identificador": ident_s}, {"_id": 0}):
        out.append(serializar_documento_datos_dispositivos(doc))
    return out


#buscar datos en coleccion MADURADOR_imei , uktimas 12 horas de forma y con opcion a buscar por un rango de fechas
#fecha_inicio y fecha_fin son strings en formato YYYY-MM-DDTHH:MM:SS
#si fecha_inicio es None, se busca desde el inicio de la coleccion
#si fecha_fin es None, se busca hasta el final de la coleccion
#si son none se busca la 12 ultimas horas segun gmt-5
#si fecha_inicio y fecha_fin son none se busca la 12 ultimas horas segun gmt-5

#fecha_inicio y fecha_fin son strings en formato YYYY-MM-DDTHH:MM:SS
async def buscar_datos_madurador_rango(imei: str, fecha_inicio: str = None, fecha_fin: str = None):
    madurador = collection(bd_gene_madurador(imei))

    if fecha_inicio is not None:
        # Cliente manda GMT-5 → usamos directo, sin conversión
        fecha_inicio = datetime.fromisoformat(fecha_inicio).replace(tzinfo=None)

    if fecha_fin is not None:
        fecha_fin = datetime.fromisoformat(fecha_fin).replace(tzinfo=None)

    if fecha_inicio is None and fecha_fin is None:
        # Docker corre UTC → restar 5h para obtener GMT-5
        fecha_fin = datetime.utcnow() - timedelta(hours=5)
        fecha_inicio = fecha_fin - timedelta(hours=12)

    cantidad_datos = await madurador.count_documents({
        "fecha": {"$gte": fecha_inicio, "$lte": fecha_fin}
    })

    if cantidad_datos > 0:
        lista_datos = []
        async for dato in madurador.find(
            {"fecha": {"$gte": fecha_inicio, "$lte": fecha_fin}},
            {"_id": 0}
        ):
            lista_datos.append(dato)

        return {
            "imei": imei,
            "fecha_inicio": fecha_inicio.isoformat(),  # ya en GMT-5, sin tocar
            "fecha_fin": fecha_fin.isoformat(),
            "cantidad_datos": cantidad_datos,
            "datos": lista_datos
        }
    else:
        return {"message": "No hay datos en la coleccion MADURADOR_imei"}



#crear empresa en la coleccion de empresas qu8e tendra nombre , descripcion , estado, identificador (obligatorio  y unico ) 
async def crear_empresa(nombre:str, descripcion:str, estado:int, identificador:str):
    empresas_collection = collection(bd_gene_madurador("empresas_madurador"))
    empresa_encontrada = await empresas_collection.find_one({"identificador":identificador},{"_id":0})
    if empresa_encontrada:
        return {"message":"Empresa ya existe en la coleccion de empresas"}
    await empresas_collection.insert_one({"nombre":nombre,"descripcion":descripcion,"estado":estado,"identificador":identificador})
    return {"message":"Empresa creada en la coleccion de empresas"}

#agregar identificador de empresa a  dispositivos de proceso_madurador  por imei
async def agregar_identificador_empresa_imei(imei: str, identificador: str):
    coleccion_1 = bd_gene("proceso_madurador")
    print(coleccion_1)
    proceso_madurador = collection(coleccion_1)
    proceso_encontrado = await proceso_madurador.find_one({"imei": imei}, {"_id": 0})
    
    if proceso_encontrado:
        print("Dispositivo encontrado en proceso_madurador")      
    else:
        print("Dispositivo no encontrado en proceso_madurador")    

    empresas_madurador = collection(bd_gene_madurador("empresas_madurador"))
    print(identificador)
    empresa_encontrada = await empresas_madurador.find_one({"identificador": identificador}, {"_id": 0})
    
    if empresa_encontrada:
        print("Identificador encontrado en empresas_madurador")
    else:
        print("Identificador no encontrado en empresas_madurador")

    # ✅ await agregado aquí
    ident_str = str(identificador)
    await proceso_madurador.update_one(
        {"imei": imei},
        {"$set": {"identificador": ident_str}}
    )
    col_ok = collection(bd_gene("proceso_madurador_ok"))
    await col_ok.update_one(
        {"imei": imei},
        {"$set": {"identificador": ident_str}},
    )

    proceso_actualizado = await proceso_madurador.find_one({"imei": imei}, {"_id": 0})
    if proceso_actualizado and "identificador" in proceso_actualizado:
        print("Campo identificador agregado correctamente")
    else:
        print("Campo identificador NO fue agregado")

    return {"message": "Identificador de empresa agregado a proceso_madurador"}
#listar dispositivos de proceso_madurador por identificador de empresa
async def listar_dispositivos_proceso_identificador_empresa(identificador:str):
    coleccion_1 = bd_gene("proceso_madurador")
    print(coleccion_1)
    proceso_madurador = collection(coleccion_1)
    datos = []
    async for dispositivo in proceso_madurador.find({"identificador":identificador},{"_id":0,"ultimo_dato._id":0}):
        datos.append(dispositivo)
    return datos

#listar todas las empresas en la coleccion de empresas_madurador
async def listar_empresas():
    coleccion_1 = bd_gene_madurador("empresas_madurador")
    print(coleccion_1)
    empresas_madurador = collection(coleccion_1)
    datos = []
    async for empresa in empresas_madurador.find({},{"_id":0}):
        datos.append(empresa)
    return datos

#poder editar empresa en la coleccion de empresas_madurador por identificador
async def editar_empresa_identificador(identificador:str, nombre:str, descripcion:str, estado:int):
    coleccion_1 = bd_gene_madurador("empresas_madurador")
    print(coleccion_1)
    empresas_madurador = collection(coleccion_1)
    empresa_encontrada = await empresas_madurador.find_one({"identificador":identificador},{"_id":0})
    if empresa_encontrada:
        await empresas_madurador.update_one(
            {"identificador": identificador},
            {"$set": {"nombre": nombre, "descripcion": descripcion, "estado": estado}},
        )
    return {"message":"Empresa editada en la coleccion de empresas"}


def _coleccion_etileno_acciones():
    return collection(bd_gene_madurador("etileno_acciones"))


PROCESO_MADURADOR_TIPOS = frozenset(
    {"Manual", "automatico", "homogenizacion", "ventilacion maduracion"}
)


async def registrar_accion_etileno(imei: str, accion: str, detalle: dict) -> None:
    col = _coleccion_etileno_acciones()
    await col.insert_one(
        {
            "imei": imei,
            "accion": accion,
            "detalle": detalle,
            "fecha": datetime.now(GMT5),
        }
    )


async def actualizar_sp_etileno_por_imei(imei: str, valor: float) -> dict:
    col = collection(bd_gene("proceso_madurador"))
    doc = await col.find_one({"imei": imei}, {"_id": 0})
    if not doc:
        return {"ok": False, "message": "Dispositivo no encontrado en proceso_madurador"}
    t = datetime.now(GMT5)
    upd = aplicar_sp_etileno_y_historial(doc, valor, t)
    await col.update_one({"imei": imei}, {"$set": upd})
    await registrar_accion_etileno(imei, "sp_etileno", {"valor": valor})
    return {"ok": True, "actualizado": upd}


async def actualizar_proceso_tipo_por_imei(imei: str, proceso: str) -> dict:
    if proceso not in PROCESO_MADURADOR_TIPOS:
        return {
            "ok": False,
            "message": f"proceso debe ser uno de: {sorted(PROCESO_MADURADOR_TIPOS)}",
        }
    col = collection(bd_gene("proceso_madurador"))
    r = await col.update_one({"imei": imei}, {"$set": {"proceso": proceso}})
    if r.matched_count == 0:
        return {"ok": False, "message": "Dispositivo no encontrado en proceso_madurador"}
    await registrar_accion_etileno(imei, "proceso", {"proceso": proceso})
    return {"ok": True}


async def actualizar_id_proceso_por_imei(imei: str, id_proceso: int) -> dict:
    col = collection(bd_gene("proceso_madurador"))
    r = await col.update_one({"imei": imei}, {"$set": {"id_proceso": id_proceso}})
    if r.matched_count == 0:
        return {"ok": False, "message": "Dispositivo no encontrado en proceso_madurador"}
    await registrar_accion_etileno(imei, "id_proceso", {"id_proceso": id_proceso})
    return {"ok": True}


async def listar_acciones_etileno(imei: Optional[str] = None) -> List[dict]:
    col = _coleccion_etileno_acciones()
    filtro = {} if not imei else {"imei": imei}
    out: List[dict] = []
    q = col.find(filtro, {"_id": 0}).sort("fecha", -1).limit(500)
    async for row in q:
        out.append(row)
    return out
