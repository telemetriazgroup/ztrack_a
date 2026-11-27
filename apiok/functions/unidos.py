from datetime import datetime, timezone, timedelta
from apiok.database import collection
from bson import ObjectId
from apiok.functions.decodificador_tk import proceso_general_unidos,estructura_termoking
from apiok.functions.historico_tk import apply_state_updates
import json
def bd_gene(imei):
    fet =datetime.now()
    part = fet.strftime('_%m_%Y')
    colect ="TUNEL_"+imei+part
    return colect

def bd_gene_unidos(imei):
    fet =datetime.now()
    colect ="UNIDOS_"+imei
    return colect


GMT5 = timezone(timedelta(hours=-5))

#ejemplo : 
#	TK868428040551750E3	
#   TK867856038562796
test = [
  {
    "imei": "868428045359407",
    "fecha": "2026-04-17T14:28:29.809000",
    "estado": 1
  },
  {
    "imei": "863576047563643",
    "fecha": "2026-04-17T14:28:55.173000",
    "estado": 1
  }
]

#funcion para agregar dispositivo a coleccion de aprobados

# crear un grupo tunel 
#la idea es crear el nombre "Tunel_miami_cot_1020" y los imei internos son "868428045359407" y "863576047563643" o mas elementos que pertenezcan a la planta 

async def agregar_grupo_tunel(grupo:str):
    #se crea la coleccion de grupo_tunel
    grupo_tunel = collection(bd_gene_unidos("grupo_tunel"))
    #se crea el grupo_tunel
    # con campo imei lista vacia por ser nuevo grupo
    grupo_tunel.insert_one({"nombre":grupo,"fecha":datetime.now(),"estado":1,"imei":[]})
    return {"message":"Grupo de tunel creado"}

#agregar imei a la coleccion de grupo_tunel
async def agregar_imei_grupo_tunel(grupo:str,imei:str):
    grupo_tunel = collection(bd_gene_unidos("grupo_tunel"))
    #se agrega el imei al grupo_tunel
    grupo_tunel.update_one({"nombre":grupo},{"$push":{"imei":imei}})
    return {"message":"Imei agregado al grupo de tunel"}
#eliminar imei de la coleccion de grupo_tunel
async def eliminar_imei_grupo_tunel(grupo:str,imei:str):
    grupo_tunel = collection(bd_gene_unidos("grupo_tunel"))
    #se elimina el imei del grupo_tunel
    grupo_tunel.update_one({"nombre":grupo},{"$pull":{"imei":imei}})
    return {"message":"Imei eliminado del grupo de tunel"}




#leer el grupo de tunel
async def leer_grupo_tunel(grupo: str):
    grupo_tunel = collection(bd_gene_unidos("grupo_tunel"))
    grupo_tunel = await grupo_tunel.find_one({"nombre": grupo}, {"_id": 0})

    if not grupo_tunel:
        return grupo_tunel

    lista_imei = grupo_tunel['imei'].copy()  # ✅ copia, no referencia
    dispositivos = []

    for imei in lista_imei:
        coleccion = collection(bd_gene_unidos(imei))
        async for dispositivo in coleccion.find({}, {"_id": 0}).sort({"fecha": -1}).limit(1):
            dispositivos.append(dispositivo)

    # Reemplazar la lista de IMEIs con los documentos encontrados
    grupo_tunel['dispositivos'] = dispositivos
    return grupo_tunel

#LEER TODOS LOS GRUPOS DE TUNEL
async def leer_todos_grupos_tunel():
    grupo_tunel = collection(bd_gene_unidos("grupo_tunel"))
    #se lee todos los grupos_tunel  y se retorna un lista de grupos
    lista_grupos = []
    async for grupo in grupo_tunel.find({},{"_id":0}):
        lista_grupos.append(grupo['nombre'])
    return lista_grupos



async def agregar_dispositivo_aprobado(imei:str):

    aprobados_madurador = collection(bd_gene_unidos("aprobados"))
    #antes de insertar validar si ya existe el dispositivo en la coleccion
    dispositivo_encontrado = await aprobados_madurador.find_one({"imei":imei},{"_id":0})
    if dispositivo_encontrado:
        return {"message":"Dispositivo ya existe en la coleccion de aprobados"}
    aprobados_madurador.insert_one({"imei":imei,"fecha":datetime.now(),"estado":1})
 
    return {"message":"Dispositivo agregado a la coleccion de aprobados"}
#editar dispositivo en la coleccion de aprobados editar el  imei  , para editar imei se debe saber cual editar atrves del _id
async def editar_dispositivo_aprobado_id(id:str,imei:str):
    aprobados_madurador = collection(bd_gene_unidos("aprobados"))
    #tener en cuenta que _id es un ObjectId
    dispositivo_encontrado = await aprobados_madurador.find_one({"_id":ObjectId(id)},{"_id":0})
    if dispositivo_encontrado:
        #return {"message":"Dispositivo ya existe en la coleccion de aprobados"}
        aprobados_madurador.update_one({"_id":ObjectId(id)},{"$set":{"imei":imei}})
    return {"message":"Dispositivo editado en la coleccion de aprobados"}


#eliminar logicamente dispositivo en la coleccion de aprobados poniendo estado a 0 
async def eliminar_dispositivo_aprobado_id(id:str):
    aprobados_madurador = collection(bd_gene_unidos("aprobados"))
    dispositivo_encontrado = await aprobados_madurador.find_one({"_id":ObjectId(id)},{"_id":0})
    if dispositivo_encontrado:
        return {"message":"Dispositivo ya existe en la coleccion de aprobados"}
    aprobados_madurador.update_one({"_id":id},{"$set":{"estado":0}})
    return {"message":"Dispositivo eliminado logicamente en la coleccion de aprobados"}

#listar dispositivos en la coleccion de aprobados
async def listar_dispositivos_aprobados():
    aprobados_madurador = collection(bd_gene_unidos("aprobados"))
    list_dispositivos = []
    async for dispositivo in aprobados_madurador.find({},{"_id":0}):
        list_dispositivos.append(dispositivo)
    return list_dispositivos


async def Procesar_Unidos_Miami():
    #buscar en coleccion dispositivo a procesar ZGRUMAD00000001
    #CONSULTAR COLECCION DE DISPOSITIVOS APROBADOS PARA MADURADOR
    fecha_actual = datetime.now(GMT5)

    aprobados_unidos = collection(bd_gene_unidos("aprobados"))
    #capturar fecha gmt-5
    #buscar en coleccion grupo_tunel los grupos que tengan estado 1
    grupo_tunel = collection(bd_gene_unidos("grupo_tunel"))
    async for grupo in grupo_tunel.find({"estado":1},{"_id":0}):
        print("grupo")
        print(grupo['nombre'])
        #agregar los imei del grupo a la lista de imei
        lista_imei = grupo['imei']
        print("lista_imei")
        print(lista_imei)
        #si la lista esta vacia retornar -1
        if len(lista_imei) == 0:
            return -1
        else:
            #navegar por la lista de imei
            for imei in lista_imei:
                print("imei")
                print(imei)
                nombre_coleccion_dispositivo =bd_gene("dispositivos")
                print("nombre_coleccion_dispositivo")
                print(nombre_coleccion_dispositivo)
                data_general_collection = collection(nombre_coleccion_dispositivo)
                #buscar si existe el dispositivo en la coleccion de dispositivos
                dispositivo_encontrado = await data_general_collection.find_one({"imei":imei},{"_id":0})

                if dispositivo_encontrado:
                    print("Dispositivo encontrado en la coleccion de dispositivos **")
                    print(dispositivo_encontrado['imei'])
                    base = bd_gene("proceso_unido")
                    print("base")
                    print(base)
                    proceso_collection = collection(base)
                    #buscar si existe el proceso en la coleccion de proceso
                    proceso_encontrado = await proceso_collection.find_one({"imei":imei},{"_id":0})
                    print("proceso_encontrado")
                    print(proceso_encontrado)
                    #procesar todo los datos del dispositivo
                    #buscar todo los datos 
                    nombre_coleccion_datos = bd_gene(imei)
                    print("nombre_coleccion_datos")
                    print(nombre_coleccion_datos)
                    dispositivo_datos = collection(nombre_coleccion_datos)
                    coleccion_transformado = collection(bd_gene_unidos(imei))

                    if proceso_encontrado:
                        #procesar todo los datos del dispositivo encontrado
                        print("Proceso encontrado en la coleccion de proceso")
                        print(proceso_encontrado['imei'])
                        #validar si existe el campo hasta
                        if 'hasta' not in proceso_encontrado:
                            proceso_encontrado['hasta'] = None
                        fecha_hasta = proceso_encontrado['hasta']
                        #buscar datos mayores a la fecha de hasta
                        
                        busqueda_ok = {"i":imei,"fecha": {"$gt": fecha_hasta}}
                        print("busqueda_ok")
                        print(busqueda_ok)
                        cantidad_datos = await dispositivo_datos.count_documents(busqueda_ok)
                        print("Cantidad de datos a procesar")
                        print(cantidad_datos)
                    
                        if cantidad_datos > 0:
                            async for dato in dispositivo_datos.find(busqueda_ok,{"_id":0}).sort({"fecha":1}).limit(500):
                                fecha_hasta = dato['fecha']

                                print(dato)
                                resultado_json = proceso_general_unidos(dato)
                                #return 0
                                print("**********los resultados de la trasformacion encontrando datos")
                                print(resultado_json)
                                coleccion_transformado.insert_one(estructura_termoking(resultado_json))
                                #TUNEL_proceso_madurador_04_2026 
                                # apply_state_updates apply_state_updates
                                cerveza = await apply_state_updates(proceso_collection, imei, resultado_json) 
                                print("cerveza")
                                print(cerveza)

                            
                            print("----modificando proceso--")
                            #actualizar campos de hasta ,ultimo_dato
                            #los campos decerveza añadir 
                            json_datos = {"hasta":fecha_hasta,"ultimo_dato":resultado_json}
                            json_datos.update(cerveza)
                            print("json_datos")
                            print(json_datos)
                            proceso_collection.update_one({"imei":imei},{"$set":json_datos})

                            print("----modificando proceso--")
                            #actualizar campos de hasta ,ultimo_dato
                            #los campos decerveza añadir 
                            json_datos = {"hasta":fecha_hasta,"ultimo_dato":resultado_json}
                            json_datos.update(cerveza)
                            print("json_datos")
                            print(json_datos)
                            proceso_collection.update_one({"imei":imei},{"$set":json_datos})
                    else:
                        print("Proceso no encontrado en la coleccion de proceso")
                        print(imei)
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
                                resultado_json = proceso_general_unidos(dato)
                                print("**********los resultados de la trasformacion")
                                print(resultado_json)
                                #guardar resultado en una rchivo test_ultimo_dato.json y reemplazar el resultado cad vez que se procese un dato
                                #antes manejar campo "fecha" a formato datetime
                                #quitar campo "fecha" de resultado_json
                                #resultado_json.pop('fecha', None)
                                #with open('test_ultimo_dato.json', 'w') as f:
                                    #json.dump(resultado_json, f)
                                #return 0
                                #guardar 
                                coleccion_transformado.insert_one(estructura_termoking(resultado_json))
                                cerveza = await apply_state_updates(proceso_collection, imei, resultado_json) 
                                print("cerveza")
                                print(cerveza)
                            print("----jewjewje--")
                            data_json={
                                "imei":imei,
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
                            proceso_collection.insert_one(data_json)
                        else:
                            print("No hay datos a procesar")



                else:
                    print("Dispositivo no encontrado en la coleccion de dispositivos")
                    print(imei)

                    

















