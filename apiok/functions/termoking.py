import json
from apiok.database import collection 
from bson import regex
from datetime import datetime, timedelta, timezone
import requests
import random
from bson import ObjectId

from typing import Dict, List, Optional, Any, Tuple
from statistics import median
from apiok.functions.ProcesadorDatosChart import ProcesadorDatosChart
from apiok.functions.decodificador_tk import preparar_trama_tk


# Datos procesados están en GMT-5; usamos este offset para online/wait/offline
GMT5 = timezone(timedelta(hours=-5))


def _ahora_gmt5() -> datetime:
    """Hora actual en GMT-5 (misma zona que los datos almacenados)."""
    return datetime.now(GMT5)


def _ahora_naive_gmt5() -> datetime:
    """Reloj local GMT-5 sin tzinfo, para comparar con fechas naive guardadas en Mongo."""
    return datetime.now(GMT5).replace(tzinfo=None)


def generar_numero(base,inicio,final):
    # Genera un número entero aleatorio entre -20 y 15
    aleatorio = random.randint(inicio, final)
    # Calcula el nuevo valor
    resultado = base + (aleatorio / 100)
    # Redondea a un decimal
    resultado_redondeado = round(resultado, 1)
    return  resultado_redondeado

def convertir_fecha_inicio(fecha_str):
    try:
        #30-05-2025_12-00-00
        return datetime.strptime(fecha_str, "%d-%m-%Y_%H-%M-%S")
    except ValueError:
        return datetime.now()- timedelta(days=30)

def convertir_fecha_inicio_ok(fecha_str):
    try:
        #30-05-2025_12-00-00
        return datetime.strptime(fecha_str, "%d-%m-%Y_%H-%M-%S")
    except ValueError:
        return datetime.now()- timedelta(days=1)
def convertir_fecha_fin(fecha_str):
    try:
        return datetime.strptime(fecha_str, "%d-%m-%Y_%H-%M-%S")
    except ValueError:
        return datetime.now() 
def invertir_texto_en_par(text: str) -> str:
    pairs = [text[i:i+2] for i in range(0, len(text), 2)]
    inverted_text = ''.join(pairs[::-1]) 
    return inverted_text
def convert_number(valve: int, divisor: int) -> float:
    val = 0.0
    if 0x7FEF <= valve <= 0x7FFF:
        val = float(valve)
    else:
        if valve > 0x7FFF:
            valve = 0xFFFF - valve
            valve += 1
            val = float(valve)
            val = -val
        else:
            val = float(valve)
        val =val/divisor
    return float(val)
def encontrar_parte_en_texto(text: str, parte: str):
    text_lower = text.lower()
    sequence_lower = parte.lower()
    index = text_lower.find(sequence_lower)
    if index != -1:
        part1 = text[:index + len(parte)]
        part2 = text[index + len(parte):]
        return part2
    else:
        return None
def texto_error(number: int) -> str:
    return f"E{number:02}"
def cortar_texto_1B04(texto, marcador):
    indice = texto.find(marcador)
    if indice != -1:
        texto_cortado = texto[:indice]
    else:
        texto_cortado = texto  # Si no se encuentra, se devuelve igual
    cantidad_letras = len(texto_cortado)
    return [texto_cortado, cantidad_letras]


def procesar_trama(cadena_general ,etiquetas,divisores,lista_caracter,valor_json={}):
    current_position_set = 0
    for idx ,num_chars in enumerate(lista_caracter):
        substring = cadena_general[current_position_set:current_position_set + num_chars]    
        if num_chars==2 and len(substring)==2 :  
            try:
                transformado = int(substring, 16)
            except ValueError:
                print("Valor no hexadecimal:", substring)
                transformado = None  #       
            #transformado =int(substring, 16)


            if substring =='FF' or substring =='FE' :
                res_trans = texto_error(98)
            elif transformado is None:
                res_trans = texto_error(99)
            else :
                if idx ==3 :
                    transformado = (transformado >> 1) & 1
                res_trans = transformado
        elif num_chars==4 and len(substring)==4 :
            inverso =invertir_texto_en_par(substring)
            try:
                index_error = A_sensor_codigo.index(inverso)
            except ValueError:
                index_error = -1  
            if index_error == -1 :
                try:
                    transformado = convert_number(
                        int(invertir_texto_en_par(substring), 16), divisores[idx]
                    )
                    res_trans = (
                        transformado
                        if transformado or transformado == 0
                        else texto_error(98)
                    )
                except ValueError:
                    res_trans = texto_error(99)
            else :
                res_trans = texto_error(index_error)
        elif num_chars==8 and len(substring)==8 :
            try:
                transformado = convert_number(
                    int(invertir_texto_en_par(substring), 16), divisores[idx]
                )
                res_trans = round(transformado / divisores[idx], 1)
            except ValueError:
                res_trans = texto_error(99)
        else :
            res_trans = texto_error(99)   
        valor_json[etiquetas[idx]]=res_trans
        current_position_set += num_chars
    return valor_json


A_sensor_eventos = ["Sensor is initializing" ,"Value not applicable (N/A)" ,"Sensor error","Sensor open","Sensor short","Sensor above",
                    "Sensor below","Sensor no comm","Sensor warm up","This is the max value that a sensor can have","Values not represent a reading"]
A_sensor_codigo = ["7FFF","7FFE","7FFD","7FFC","7FFB","7FFA","7FF9","7FF8","7FF7","7FEF","7FF0"]
A_sensor_readout_dataset = ["temp_supply_1","temp_supply_2","return_air","evaporation_coil","condensation_coil","compress_coil_1","compress_coil_2",
                          "ambient_air","cargo_1_temp","cargo_2_temp","cargo_3_temp","cargo_4_temp","relative_humidity","avl","suction_pressure",
                          "discharge_pressure","line_voltage","line_frequency","consumption_ph_1","consumption_ph_2","consumption_ph_3","co2_reading",
                          "o2_reading","evaporator_speed","condenser_speed","battery_voltage","power_kwh","power_trip_reading","power_trip_duration",
                          "suction_temp","discharge_temp","supply_air_temp","return_air_temp","dl_battery_temp","dl_battery_charge","power_consumption",
                          "power_consumption_avg","suction_pressure_2","suction_temp_2"]
A_sensor_caracter = [4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,8,8,8,4,4,4,4,4,4,4,4,4,4]
A_sensor_divisor = [10,10,10,10,10,10,10,10,10,10,10,10,1,1,100,100,1,1,10,10,10,10,10,1,1,10,10,10,1,10,10,10,10,100,100,100,100,100,10]
A_sensor_readout_set = ["alarm_present","set_point","capacity_load","power_state","controlling_mode","humidity_control","humidity_set_point",
                          "fresh_air_ex_mode","fresh_air_ex_rate","fresh_air_ex_delay","set_point_o2","set_point_co2","defrost_term_temp","defrost_interval","water_cooled_conde",
                          "usda_trip","evaporator_exp_valve","suction_mod_valve","hot_gas_valve","economizer_valve"]
A_sensor_caracter_set = [4,4,4,2,2,2,2,2,4,4,4,4,4,2,2,2,2,2,2,2]
A_sensor_divisor_set = [1,100,1,1,1,1,1,1,1,10,10,10,100,1,1,1,1,1,1,1]
A_sensor_readout_alarma = ["numero_alarma","alarma_01","alarma_02","alarma_03","alarma_04","alarma_05","alarma_06","alarma_07","alarma_08","alarma_09","alarma_10"]
A_sensor_caracter_alarma = [4,4,4,4,4,4,4,4,4,4,4]
A_sensor_divisor_alarma =  [1,1,1,1,1,1,1,1,1,1,1]
palabras = ["82A700","82A701","82A706"]
#conjunto de etiquetas 
conjunto_etiquetas = A_sensor_readout_dataset + A_sensor_readout_set + A_sensor_readout_alarma 
def procesar_texto_h(trama,data={}):
    #50.0,2.0,5.0,31.5,51.5
    #50.0,2.0,5.0,30.8,52.5,00001
    #0,  ,1  ,2  ,3   ,4   ,5
    lista=[]
    set_p=None
    suply=None
    humedad=None
    conju = None
    heter = None
    evap_baja = None
    evap_alta = None

    if trama : 
        #lista = [float(x) for x in trama.split(",")]
        lista = trama.split(',')
        set_p =  lista[0]
        suply =  lista[4]
        humedad =  lista[3]
        conju = lista[5]
        print("+++++++")
        print(conju)
        print("+++++++")

        if conju : 
            heter = 1 if '1' in conju[:3] else 0
            print(conju)
            try:
                evap_baja = conju[3]
            except IndexError:
                evap_baja = None
            try:
                evap_alta = conju[3]
            except IndexError:
                evap_alta = None
            #evap_baja = conju[3]
            #evap_alta = conju[4]

    print ("debe entraar aqui para val")
    json_val = {
        "temp_supply_1": float(suply),
        "temp_supply_2": "E99",
        "return_air": float(suply),
        "evaporation_coil": "E99",
        "condensation_coil": "E99",
        "compress_coil_1": "E99",
        "compress_coil_2": "E99",
        "ambient_air": "E99",
        "cargo_1_temp": float(heter),
        "cargo_2_temp": float(evap_baja) if evap_baja else None,
        "cargo_3_temp": float(evap_alta) if evap_alta else None,
        "cargo_4_temp": "E01",
        "relative_humidity": humedad,
        "avl": "E01",
        "suction_pressure": "E01",
        "discharge_pressure": "E01",
        "line_voltage": "E99",
        "line_frequency": "E07",
        "consumption_ph_1": "E99",
        "consumption_ph_2": "E99",
        "consumption_ph_3": "E99",
        "co2_reading": "E01",
        "o2_reading": "E01",
        "evaporator_speed": "E99",
        "condenser_speed": "E99",
        "battery_voltage": "E99",
        "power_kwh": "E99",
        "power_trip_reading": "E99",
        "power_trip_duration": "E99",
        "suction_temp": "E01",
        "discharge_temp": "E01",
        "supply_air_temp": "E99",
        "return_air_temp": "E99",
        "dl_battery_temp": "E99",
        "dl_battery_charge": "E99",
        "power_consumption": "E99",
        "power_consumption_avg": "E99",
        "suction_pressure_2": "E01",
        "suction_temp_2": "E00",
        "alarm_present": "E99",
        "set_point": float(set_p),
        "capacity_load": "E00",
        "power_state": 1,
        "controlling_mode": "E99",
        "humidity_control": "E99",
        "humidity_set_point": "E98",
        "fresh_air_ex_mode": "E99",
        "fresh_air_ex_rate": "E01",
        "fresh_air_ex_delay": "E01",
        "set_point_o2": "E01",
        "set_point_co2": "E01",
        "defrost_term_temp": "E99",
        "defrost_interval": "E99",
        "water_cooled_conde": "E99",
        "usda_trip": "E99",
        "evaporator_exp_valve": "E98",
        "suction_mod_valve": "E98",
        "hot_gas_valve": "E98",
        "economizer_valve": "E98"

    }
    return json_val


def procesar_etileno(trama,data={}):
    #101.20,0,0,120,3
    # d7 -> (ppm_etileno, tiempo_inyeccion, tiempo_delay, setpoint_etileno, estado_etileno)
    #0,  ,1  ,2  ,3   ,4   
    lista=[]
    ppm_etileno=None
    tiempo_inyeccion=None
    tiempo_delay=None
    setpoint_etileno = None
    estado_etileno = None
    if trama :
        lista = trama.split(',')
        if len(lista)==5 :
            data.setdefault("ethylene", float(lista[0])) 
            data.setdefault("inyeccion_hora", float(lista[1])) 
            data.setdefault("sp_ethyleno", float(lista[3])) 
            data.setdefault("stateProcess", str(lista[4])) 
        else :
            data.setdefault("ethylene", None) 
            data.setdefault("inyeccion_hora", None) 
            data.setdefault("sp_ethyleno", None) 
            data.setdefault("stateProcess", None)             
    return data 


def procesar_texto(texto,palabras,data={}):
    data_json={}
    if texto :
        if isinstance(texto, str) and (
            "82A7" in texto.upper() or "1B02" in texto.upper() or "1B1B" in texto.upper()
        ):
            texto = preparar_trama_tk(texto) or texto
        for index ,palabra in enumerate(palabras):
            posicion = texto.find(palabra)  # Buscar posición inicial
            if posicion != -1:
                cadena_ok = encontrar_parte_en_texto(texto,palabras[index])
                cadena_ok =cortar_texto_1B04(cadena_ok,"1B04FF") 
                cadena_ok =cadena_ok[0]
                if index== 0 :
                    data_json = procesar_trama(cadena_ok ,A_sensor_readout_dataset,A_sensor_divisor,A_sensor_caracter,data)
                elif index== 1 :
                    data_json = procesar_trama(cadena_ok ,A_sensor_readout_set,A_sensor_divisor_set,A_sensor_caracter_set,data)
                elif index== 2 :
                    data_json = procesar_trama(cadena_ok ,A_sensor_readout_alarma,A_sensor_divisor_alarma,A_sensor_caracter_alarma,data)
                else :
                    data_json = procesar_trama("" ,[],[],[],data)
            else :
                data_json = procesar_trama("" ,[],[],[],data)
    return data_json
def proceso_general_termo_king(data):
    total ={}
    for key, value in data.items():

        if key.startswith("d") and key[1:].isdigit():
            #print("jete")
            if value :
                resultado_json = procesar_texto(value,palabras,total)
                total =resultado_json
        if key=="val" :
            #print("****pasamos detectamos val **** ")
            #print("???")
            #print(value)
            #print("???")
            if value :
                resultado_json = procesar_texto_h(value,total)
                total =resultado_json
        if key=="d07":
            #print("****pasamos detectamos d07 **** ")
            #print("#cadena para etileno")
            #print(value)
            #print("???")
            if value :
                resultado_json = procesar_etileno(value,total)
                if data['i']=="UNIT333,ZGRU9999993":
                    total['ethylene']=total['stateProcess']
                    #print("cadena etileno procesada")
                    #print(resultado_json)
                
                total =resultado_json


    #aqui agregamos lo que falta 


    total['imei']=data['i']
    total['ip']=data['ip']
    total['device']=data['d01']
    total['fecha']=data['fecha']
    return total

def bd_gene(imei):
    """Nombre de colección mensual según calendario GMT-5 (no reloj del servidor)."""
    fet = _ahora_naive_gmt5()
    part = fet.strftime('_%m_%Y')
    colect ="TK_"+imei+part
    return colect


def _nombres_coleccion_control_gmt5() -> List[str]:
    """Mes actual y anterior en GMT-5 (transición fin de mes / desfase UTC)."""
    ahora = _ahora_naive_gmt5()
    actual = "TK_control" + ahora.strftime("_%m_%Y")
    anterior = "TK_control" + (ahora.replace(day=1) - timedelta(days=1)).strftime("_%m_%Y")
    return [actual, anterior] if actual != anterior else [actual]


async def _buscar_control_pendiente(imei: str):
    """Devuelve (colección, documento) del comando pendiente; prueba mes GMT-5 y el anterior."""
    for nombre in _nombres_coleccion_control_gmt5():
        col = collection(nombre)
        doc = await col.find_one({"imei": imei, "estado": 1}, {"_id": 0})
        if doc:
            return col, doc
    return collection(_nombres_coleccion_control_gmt5()[0]), None


async def _cancelar_comandos_pendientes_control(imei: str, ahora: datetime) -> None:
    """Anula comandos pendientes en colección control del mes GMT-5 y el anterior."""
    for nombre in _nombres_coleccion_control_gmt5():
        col = collection(nombre)
        await col.update_many(
            {"imei": imei, "estado": 1},
            {"$set": {"estado": 3, "fecha_ejecucion": ahora}},
        )

def bd_gene_fecha(imei,fecha):
    colect ="TK_"+imei+"_"+fecha
    return colect

def bd_oficial(imei="",periodo=""):
    per_actual = datetime.now().year
    bd_ok ="OFICIAL_"+str(per_actual)
    #if imei!=""and periodo!="" :
    if imei!="" :
        bd_ok = str(imei)+"_"+bd_ok
    return bd_ok
def obtener_meses_entre_fechas(fecha_inicial_str, fecha_final_str):
    res=[]
    formato = "%d-%m-%Y_%H-%M-%S"
    ahora = datetime.now()
    if fecha_inicial_str == "0":
        fecha_inicial = ahora - timedelta(hours=12)
    else:
        try:
            fecha_inicial = datetime.strptime(fecha_inicial_str, formato)
        except ValueError:
            return res
    # Procesar fecha final
    if fecha_final_str == "0":
        fecha_final = ahora
    else:
        try:
            fecha_final = datetime.strptime(fecha_final_str, formato)
        except ValueError:
            return res
    if fecha_final <= fecha_inicial:
        return res
    # Generar lista de meses entre las fechas
    meses = []
    anio = fecha_inicial.year
    mes = fecha_inicial.month
    while anio < fecha_final.year or (anio == fecha_final.year and mes <= fecha_final.month):
        meses.append(f"{mes:02d}_{anio}")
        mes += 1
        if mes > 12:
            mes = 1
            anio += 1
    res=[fecha_inicial,fecha_final,meses]
    return res
def generar_filtros_por_mes(meses, fecha_inicial, fecha_final):
    filtros = []
    for i, mes_anio in enumerate(meses):
        mes, anio = map(int, mes_anio.split('_'))
        inicio_mes = datetime(anio, mes, 1)
        if mes == 12:
            fin_mes = datetime(anio + 1, 1, 1) - timedelta(seconds=1)
        else:
            fin_mes = datetime(anio, mes + 1, 1) - timedelta(seconds=1)
        if len(meses) == 1:
            filtros.append({"fecha": {"$gte": fecha_inicial,"$lte": fecha_final}})
        else:
            if i == 0:
                filtros.append({"fecha": {"$gte": fecha_inicial,"$lte": fin_mes}})
            elif i == len(meses) - 1:
                filtros.append({"fecha": {"$gte": inicio_mes,"$lte": fecha_final}})
            else:
                filtros.append({"fecha": {"$gte": inicio_mes,"$lte": fin_mes}})
    return filtros
 
async def Guardar_Datos(ztrack_data: dict) -> dict:
    ahora = _ahora_naive_gmt5()
    ztrack_data['fecha'] = ahora
    comando ="sin comandos pendientes"
    Hay_dispositivo=""
    data_collection = collection(bd_gene(ztrack_data['i']))
    #COLECCION PARA TODOS LOS DISPOSITIVOS
    dispositivos_collection = collection(bd_gene('dispositivos'))
    #AQUI SE GUARDA LA TRAMA 
    notificacion = await data_collection.insert_one(ztrack_data)
    new_notificacion = await data_collection.find_one({"_id": notificacion.inserted_id},{"_id":0})
    #Verificar que exista el dispositivo en el registro
    dispositivo_encontrado = await dispositivos_collection.find_one({"imei": ztrack_data['i'],"estado":1},{"_id":0})
    if dispositivo_encontrado is not None:
        try:
            Hay_dispositivo= dispositivo_encontrado['imei'] 
            print("Elemento encontrado")
        except ValueError:
            print("NO SE ENCONTRO CONTROL")
    verificar_dispositivo = await dispositivos_collection.update_one({"imei": ztrack_data['i'],"estado":1},{"$set":{"ultimo_dato": ahora}}) if Hay_dispositivo else await dispositivos_collection.insert_one({"imei":ztrack_data['i'],"estado":1,"fecha": ahora ,"tipo":"TermoKing"})
    control_collection, control_encontrado = await _buscar_control_pendiente(ztrack_data['i'])
    if control_encontrado :
        veces_control = control_encontrado['estado']-1 if control_encontrado['comando'] else 0
        comando = control_encontrado['comando']
        actualizar_comando = await control_collection.update_one({"imei": ztrack_data['i'],"estado":1},{"$set":{"estado": veces_control,"status":2,"fecha_ejecucion": ahora}})
    return comando

#funcion para consultar a coleccion cerro_prieto_ultimo el imei es "860389053949943"

async def consultar_trama_ultimo(imei: str) -> dict:
    cerro_prieto_ultimo_db = collection("cerro_prieto_ultimo")
    resultado = await cerro_prieto_ultimo_db.find_one({"imei": imei},{"_id":0})
    return resultado if resultado else {}

async def consultar_starcool_cerro_prieto(ztrack_data: dict) -> dict:
    imei = str(ztrack_data['imei']) if ztrack_data['imei'] else None
    conforme_collection = collection("cerro_prieto")
    if imei :
        fecha_inicio = convertir_fecha_inicio_ok(ztrack_data['start_date']) if ztrack_data['start_date'] else datetime.now() - timedelta(days=1)
        fecha_fin = convertir_fecha_fin(ztrack_data['end_date']) if ztrack_data['end_date'] else datetime.now()
        query = {"fecha": {"$gte": fecha_inicio, "$lte": fecha_fin},"imei":imei }

        notificacion_procesos=[]
        async for notificacion_proceso in conforme_collection.find(query,{"_id":0}).sort({"fecha":-1}).limit(100):
            #fecha_ok=notificacion_proceso['fecha']
            if notificacion_proceso['starcool_cerro_prieto'] :
                notificacion_proceso['starcool_cerro_prieto']['fecha']= notificacion_proceso['fecha']
                notificacion_procesos.append(notificacion_proceso['starcool_cerro_prieto'])

        procesar_chart = ProcesadorDatosChart()
        chart_simple = procesar_chart.procesar_datos(
        data=notificacion_procesos,
        campos_a_graficar=['st_4', 'st_5', 'st_6'],  # Solo estos campos
        mapeo_personalizado={
            'st_4': ' CO₂ Sensor 1',
            'st_5': ' CO₂ Sensor 2',
            'st_6': ' CO₂ Sensor 3',
        }
        )

        res = {
            "start_date": fecha_inicio,
            "end_date": fecha_fin,
            "limit": ztrack_data['limit'],
            "graficas": chart_simple,
            #"data": notificacion_procesos
        }


        #chart_data = procesar_chart.procesar_datos_chart(res['data'], 'fecha', 'temp_supply_1')
        return res 
       
    else :
        return {}


SECTORES_CERRO_PRIETO_GRAFICA = (
    "starcool_cerro_prieto",
    "atmosfera_controlada",
    "inyectores",
    "madurador",
)


def _fecha_doc_cerro_prieto(val: Any) -> Optional[datetime]:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val
    if isinstance(val, dict) and "$date" in val:
        raw = val["$date"]
        if isinstance(raw, datetime):
            return raw
        if isinstance(raw, str):
            try:
                return datetime.fromisoformat(raw.replace("Z", "+00:00")).replace(tzinfo=None)
            except ValueError:
                return None
    return None


def _valor_grafica_cerro_prieto(v: Any, sector: Optional[str] = None) -> Any:
    """None si no se grafica: 0 numérico; en starcool_cerro_prieto también 25.5."""
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)) and v == 0:
        return None
    if (
        sector == "starcool_cerro_prieto"
        and isinstance(v, (int, float))
        and v == 25.5
    ):
        return None
    return v


def _clave_orden_sector(k: str) -> Any:
    base, _, suf = k.rpartition("_")
    if base and suf.isdigit():
        return (base, int(suf))
    return (k, 0)


def _rango_fechas_cerro_prieto(
    start_date: Optional[str], end_date: Optional[str]
) -> tuple[datetime, datetime]:
    """Rangos interpretados en GMT-5 (naive) cuando aplica 'ahora' o ventana de 12 h."""
    def _tiene(s: Optional[str]) -> bool:
        return bool(s and str(s).strip() not in ("", "0", "None"))

    ahora = _ahora_naive_gmt5()
    if _tiene(start_date) and _tiene(end_date):
        return convertir_fecha_inicio_ok(start_date), convertir_fecha_fin(end_date)
    fin = ahora
    if _tiene(end_date) and not _tiene(start_date):
        fin = convertir_fecha_fin(end_date)
        return fin - timedelta(hours=12), fin
    if _tiene(start_date) and not _tiene(end_date):
        ini = convertir_fecha_inicio_ok(start_date)
        return ini, ahora
    return fin - timedelta(hours=12), fin


def _madurador_indice_max(bloque: dict) -> int:
    max_idx = 0
    for k in bloque:
        if not k.startswith("mad_"):
            continue
        suf = k.split("_", 1)[-1]
        if suf.isdigit():
            max_idx = max(max_idx, int(suf))
    return max_idx


def _es_madurador_tipo_ripener(doc: dict, bloque: dict) -> bool:
    """
    Tipo 1 (RIPENER / 6 campos): mad_1..mad_6 con semántica de etileno y tiempo.
    Tipo 2 (STARCOOL / 18 campos): sensores y setpoints en mad_1..mad_18.
    """
    if not isinstance(bloque, dict) or not bloque:
        return False
    max_idx = _madurador_indice_max(bloque)
    if max_idx <= 6:
        return True
    device = str(doc.get("device") or "").upper()
    if device == "RIPENER":
        return True
    return False


def _valor_numerico_cerro_tk(doc: dict, clave: str) -> Any:
    """Extrae número del documento TK; códigos E01/E100 → None."""
    v = doc.get(clave)
    if v is None:
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, str):
        s = v.strip()
        if not s or s.upper().startswith("E"):
            return None
        try:
            return float(s)
        except ValueError:
            return None
    return None


def _homologar_madurador_cerro_prieto(doc: dict) -> dict:
    """
    Unifica mad_1..mad_22 según datos_cerro.md para gráficas CerroPrietoSeries.
    """
    out = dict(doc)
    bloque = doc.get("madurador")
    if not isinstance(bloque, dict) or not bloque:
        return out

    if _es_madurador_tipo_ripener(doc, bloque):
        orig = bloque
        homologado = {
            "mad_1": _valor_numerico_cerro_tk(doc, "power_state"),
            "mad_2": _valor_numerico_cerro_tk(doc, "set_point"),
            "mad_3": _valor_numerico_cerro_tk(doc, "temp_supply_1"),
            "mad_4": _valor_numerico_cerro_tk(doc, "return_air"),
            "mad_5": _valor_numerico_cerro_tk(doc, "evaporation_coil"),
            "mad_6": _valor_numerico_cerro_tk(doc, "condensation_coil"),
            "mad_7": _valor_numerico_cerro_tk(doc, "cargo_1_temp"),
            "mad_8": _valor_numerico_cerro_tk(doc, "cargo_2_temp"),
            "mad_9": _valor_numerico_cerro_tk(doc, "cargo_3_temp"),
            "mad_10": _valor_numerico_cerro_tk(doc, "cargo_4_temp"),
            "mad_11": _valor_numerico_cerro_tk(doc, "relative_humidity"),
            "mad_12": _valor_numerico_cerro_tk(doc, "avl"),
            "mad_13": _valor_numerico_cerro_tk(doc, "co2_reading"),
            "mad_14": _valor_numerico_cerro_tk(doc, "o2_reading"),
            "mad_15": _valor_numerico_cerro_tk(doc, "humidity_set_point"),
            "mad_16": _valor_numerico_cerro_tk(doc, "set_point_co2"),
            "mad_17": orig.get("mad_3"),
            "mad_18": orig.get("mad_1"),
            "mad_19": orig.get("mad_2"),
            "mad_20": orig.get("mad_4"),
            "mad_21": orig.get("mad_5"),
            "mad_22": orig.get("mad_6"),
        }
    else:
        homologado = {}
        for i in range(1, 23):
            key = f"mad_{i}"
            if i <= 18:
                homologado[key] = bloque.get(key)
            else:
                homologado[key] = None

    out["madurador"] = homologado
    return out


async def _filas_cerro_prieto_en_rango(
    imei_ok: str, fecha_inicio: datetime, fecha_fin: datetime
) -> List[dict]:
    cerro_db = collection("cerro_prieto")
    query = {"imei": imei_ok, "fecha": {"$gte": fecha_inicio, "$lte": fecha_fin}}
    rows: List[dict] = []
    async for doc in cerro_db.find(query, {"_id": 0}).sort("fecha", 1):
        rows.append(_homologar_madurador_cerro_prieto(doc))
    return rows


def _fechas_iso_desde_filas(rows: List[dict]) -> List[str]:
    out: List[str] = []
    for doc in rows:
        f = _fecha_doc_cerro_prieto(doc.get("fecha"))
        out.append(f.isoformat() if f else "")
    return out


def _series_por_sectores(
    rows: List[dict], sectores: tuple[str, ...]
) -> Dict[str, Dict[str, List[Any]]]:
    series_por_sector: Dict[str, Dict[str, List[Any]]] = {s: {} for s in sectores}
    for sector in sectores:
        claves: set[str] = set()
        for doc in rows:
            bloque = doc.get(sector)
            if isinstance(bloque, dict):
                claves.update(bloque.keys())
        ordenadas = sorted(claves, key=_clave_orden_sector)
        for ck in ordenadas:
            arr: List[Any] = []
            for doc in rows:
                bloque = doc.get(sector)
                if not isinstance(bloque, dict) or ck not in bloque:
                    arr.append(None)
                else:
                    arr.append(_valor_grafica_cerro_prieto(bloque[ck], sector))
            series_por_sector[sector][ck] = arr
    return series_por_sector


async def series_temporales_cerro_prieto(
    imei: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> dict:
    """
    Lee la colección cerro_prieto por imei y rango en fecha.
    Sin fechas válidas: últimas 12 h en GMT-5 (naive, alineado a la BD). Proyección sin _id.
    Agrupa por sector y por clave interna (p. ej. mad_1) en arrays alineados a fechas;
    el valor 0 se expone como null para no graficarlo.
    """
    imei_ok = str(imei).strip() if imei else ""
    if not imei_ok:
        return {}

    fecha_inicio, fecha_fin = _rango_fechas_cerro_prieto(start_date, end_date)
    if fecha_fin < fecha_inicio:
        fecha_inicio, fecha_fin = fecha_fin, fecha_inicio

    rows = await _filas_cerro_prieto_en_rango(imei_ok, fecha_inicio, fecha_fin)
    fechas = _fechas_iso_desde_filas(rows)
    series_por_sector = _series_por_sectores(rows, SECTORES_CERRO_PRIETO_GRAFICA) 

    return {
        "imei": imei_ok,
        "timezone_datos": "GMT-5",
        "start_date": fecha_inicio.isoformat(),
        "end_date": fecha_fin.isoformat(),
        "puntos": len(fechas),
        "fechas": fechas,
        "series": series_por_sector,
    }


async def series_temporales_cerro_prieto_sector(
    imei: str,
    sector: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> Optional[dict]:
    """
    Igual que series_temporales_cerro_prieto pero solo un sector:
    `series` es plano { clave: array } (sin anidar por nombre de sector).
    """
    if sector not in SECTORES_CERRO_PRIETO_GRAFICA:
        return None
    imei_ok = str(imei).strip() if imei else ""
    if not imei_ok:
        return {}

    fecha_inicio, fecha_fin = _rango_fechas_cerro_prieto(start_date, end_date)
    if fecha_fin < fecha_inicio:
        fecha_inicio, fecha_fin = fecha_fin, fecha_inicio

    rows = await _filas_cerro_prieto_en_rango(imei_ok, fecha_inicio, fecha_fin)
    fechas = _fechas_iso_desde_filas(rows)
    solo = _series_por_sectores(rows, (sector,))

    return {
        "imei": imei_ok,
        "sector": sector,
        "timezone_datos": "GMT-5",
        "start_date": fecha_inicio.isoformat(),
        "end_date": fecha_fin.isoformat(),
        "puntos": len(fechas),
        "fechas": fechas,
        "series": solo[sector],
    }


async def Procesar_Trama(limite: int = 500) :
    # Silenciar print flood en hot path (~300 IMEIs). Activar con APIOK_VERBOSE_PRINTS=1
    import os as _os
    if _os.getenv("APIOK_VERBOSE_PRINTS", "0") != "1":
        def print(*_a, **_k):  # noqa: A001 — shadow builtins in this function only
            return None
    #pedir todo los dispositivos afiliados 
    data_general_collection = collection(bd_gene("dispositivos"))
    print("EyoooZ")
    #print(bd_gene("dispositivos"))
    notificacions=[]
    secuencia_notificacions = []
    _tramas_procesadas = 0
    _limite = max(1, int(limite or 500))

    async for notificacion in data_general_collection.find({"estado":1},{"_id":0}).sort({"created_at":-1}):
        notificacion_procesos = []

        if(notificacion['imei'] =="860389053949943" or notificacion['imei'] =="868428044554560") :
            print("procesando cerro prieto->")
            print(notificacion['imei'])



        notificacions.append(notificacion)
        proceso_collection = collection(bd_gene("proceso"))
        imei =  notificacion['imei'] if notificacion['imei'] else None
        #print("imei es:")
        #print(imei)

        #print("********")
        #print(notificacion['imei'])
        if imei :
            #print("oliii")
            base_collection = collection(bd_gene(notificacion['imei']))
            conforme =str(notificacion['imei'])+"OK"
            conforme_collection = collection(bd_gene(conforme))

            coincidencia_dato = await proceso_collection.find_one({"imei":notificacion['imei'] ,"estado":1},{"_id":0})
            ultimo_validado = None
            #se entinede que no hay datos buscamos todo
            #print("jejeje")
            #print(coincidencia_dato)
            if coincidencia_dato :
                #sino existe etiqueta hasta , darlo como none , contralar error de campo hasta de key
                if 'hasta' not in coincidencia_dato:
                    coincidencia_dato['hasta'] = None
  
            

                fecha_ok =coincidencia_dato['hasta']
                #si fecha_ok es None,asumir fecha de hoy menos una hora para busqueda 
                if fecha_ok is None:
                    #hora esta en gmt-5
                    #"i": {"$in": ["120a", "130b"]}
                    busqueda_ok = {"i":notificacion['imei'] ,"estado":1}
                    #busqueda_ok = {"i": {"$in": ["860389053949943","868428044554560"] },"estado":1}

                else : 
                    busqueda_ok = {"i":notificacion['imei'] ,"estado":1, "fecha": {"$gt": fecha_ok}}
                    #busqueda_ok = {"i": {"$in": ["860389053949943","868428044554560"] },"estado":1, "fecha": {"$gt": fecha_ok}}


                #async for notificacion_proceso in base_collection.find({"i":notificacion['imei'] ,"estado":1, "fecha": {"$gt": coincidencia_dato["hasta"]}},{"_id":0}).sort({"fecha":-1}):
                #busqueda de cerro prieto 

                async for notificacion_proceso in base_collection.find(busqueda_ok,{"_id":0}).sort({"fecha":-1}).limit(_limite - _tramas_procesadas):
                    if _tramas_procesadas >= _limite:
                        break

                    fecha_ok=notificacion_proceso['fecha']
                    notificacion_procesos.append(notificacion_proceso)
                    _tramas_procesadas += 1
                    validado_json = proceso_general_termo_king(notificacion_proceso)
                    #print("######333333")
                    #print(notificacion_proceso)

                    #print("######333333")
                    print("coincidencia de dato")
                    print(coincidencia_dato)


                    ### en este sector viene la evaluacion de cerro prieto"     860389053949943

                    if(notificacion_proceso['i'] =="860389053949943" or notificacion_proceso['i'] =="868428044554560") :
                        print("procesando cerro prieto XD")



                        if notificacion_proceso['i'] =="868428044554560":
                            #vericar que exista campo rs , de no existir salir del proceso
                            ##primero 
                            notificacion_proceso['i'] ="860389053949943"
                        cerro_prieto_ultimo_db = collection("cerro_prieto_ultimo")
                        #consultamos si existe datos en cerro_prieto_ultimo y de exitir nos quedamos con el campo fecha
                        cerro_prieto_ultimo_data = await cerro_prieto_ultimo_db.find_one({"imei": notificacion_proceso['i']},{"_id":0})
                        if cerro_prieto_ultimo_data :
                            fecha_ok = cerro_prieto_ultimo_data['fecha']

                        else :
                            fecha_ok = None





                        print("rs")
                        print(notificacion_proceso['rs'])
                        print("d02")
                        print(notificacion_proceso['d02'])
                        if not notificacion_proceso['rs'] :
                            continue
                        else :
                            #modificar rs para que incluya "STARCOOL_CONSULTA:"+ campo d02 +"&"+campo rs , sino hay campo d02 no modificar rs
                            if  notificacion_proceso['d02'] :
                                notificacion_proceso['rs'] = "STARCOOL_CONSULTA:"+ notificacion_proceso['d02'] +"&"+ notificacion_proceso['rs']
                                print("rs modificado")
                                print(notificacion_proceso['rs'])
                        print("procesando cerro prieto")
                        print(validado_json)
                        trama_extra =  notificacion_proceso['rs'] if notificacion_proceso['rs'] else None
                        #trama_extra = notificacion_proceso['rs']
                        # procesar_cerro_prieto()
                        if trama_extra :
                            trama_cerro_prieto = procesar_cerro_prieto(trama_extra)
                            print("trama cerro prieto procesada")
                            print(trama_cerro_prieto)
                            #unir los dos json 
                            validado_json['imei'] = notificacion_proceso['i']
                            trama_cerro_prieto.update(validado_json)
                            print("json final cerro prieto")
                            print(trama_cerro_prieto)
                            #guardar trama_cerro_prieto en coleccion cerro_prieto
                            cerro_prieto_db = collection("cerro_prieto")

                            guardar_cerro_prieto = await cerro_prieto_db.insert_one(trama_cerro_prieto)
                            # insertar en coleccion cerro_prieto_ultimo el ultimo dato disponible de cerro prieto
                            
                            trama_cerro_prieto.pop("_id", None)  # <-- esta línea es clave

                            actualizar_cerro_prieto_ultimo = await cerro_prieto_ultimo_db.update_one(
                                {"imei": notificacion_proceso['i']},
                                {"$set": trama_cerro_prieto},
                                upsert=True
                            )
                            #
                            print("guarado en cerro prieto ok")
                            

                    ### en este sector viene la evaluacion de cerro prieto

                    ok_conforme = await conforme_collection.insert_one(validado_json)
                    ultimo_validado = validado_json

                    #actualizar a cada proceso a estado 2
                    estado_dos = await base_collection.update_one({"fecha":notificacion_proceso['fecha']},{"$set":{"estado":2}})
                ok_proceso = await proceso_collection.update_one({"imei":notificacion['imei']},{"$set":{"hasta":fecha_ok}})
                if ultimo_validado is not None:
                    await _upsert_fleet_latest_termoking(notificacion['imei'], ultimo_validado)
            else :

                fecha_ok =None
                async for notificacion_proceso in base_collection.find({"i":notificacion['imei'] ,"estado":1},{"_id":0}).sort({"fecha":1}).limit(max(1, _limite - _tramas_procesadas)):
                    if _tramas_procesadas >= _limite:
                        break
                    print("no hay coincidencia de dato")
                    print(notificacion['imei'])
                    fecha_ok=notificacion_proceso['fecha']
                    notificacion_procesos.append(notificacion_proceso)
                    _tramas_procesadas += 1
                    validado_json = proceso_general_termo_king(notificacion_proceso)
                    ultimo_validado = validado_json
                    #### en este sector viene la evaluacion de cerro prieto

                    if(notificacion_proceso['i'] =="860389053949943" or notificacion_proceso['i'] =="868428044554560") :
                        print("procesando cerro prieto XD")

                        cerro_prieto_ultimo_db = collection("cerro_prieto_ultimo")
                        #consultamos si existe datos en cerro_prieto_ultimo y de exitir nos quedamos con el campo fecha
                        cerro_prieto_ultimo_data = await cerro_prieto_ultimo_db.find_one({"imei": notificacion_proceso['i']},{"_id":0})
                        if cerro_prieto_ultimo_data :
                            fecha_ok = cerro_prieto_ultimo_data['fecha']
                        else :
                            fecha_ok = None

                        if notificacion_proceso['i'] =="868428044554560":
                            #vericar que exista campo rs , de no existir salir del proceso
                            ##primero 
                            notificacion_proceso['i'] ="860389053949943"
                        print("rs")
                        print(notificacion_proceso['rs'])
                        print("d02")
                        print(notificacion_proceso['d02'])
                        if not notificacion_proceso['rs'] :
                            continue
                        else :
                            #modificar rs para que incluya "STARCOOL_CONSULTA:"+ campo d02 +"&"+campo rs , sino hay campo d02 no modificar rs
                            if  notificacion_proceso['d02'] :
                                notificacion_proceso['rs'] = "STARCOOL_CONSULTA:"+ notificacion_proceso['d02'] +"&"+ notificacion_proceso['rs']
                                print("rs modificado")
                                print(notificacion_proceso['rs'])
                        print("procesando cerro prieto")
                        print(validado_json)
                        trama_extra =  notificacion_proceso['rs'] if notificacion_proceso['rs'] else None
                        #trama_extra = notificacion_proceso['rs']
                        # procesar_cerro_prieto()
                        if trama_extra :
                            trama_cerro_prieto = procesar_cerro_prieto(trama_extra)
                            print("trama cerro prieto procesada")
                            print(trama_cerro_prieto)
                            #unir los dos json 
                            validado_json['imei'] = notificacion_proceso['i']

                            trama_cerro_prieto.update(validado_json)
                            print("json final cerro prieto")
                            print(trama_cerro_prieto)
                            #guardar trama_cerro_prieto en coleccion cerro_prieto
                            cerro_prieto_db = collection("cerro_prieto")
                            guardar_cerro_prieto = await cerro_prieto_db.insert_one(trama_cerro_prieto)
                            # insertar en coleccion cerro_prieto_ultimo el ultimo dato disponible de cerro prieto
                            
                            trama_cerro_prieto.pop("_id", None)  # <-- esta línea es clave

                            actualizar_cerro_prieto_ultimo = await cerro_prieto_ultimo_db.update_one(
                                {"imei": notificacion_proceso['i']},
                                {"$set": trama_cerro_prieto},
                                upsert=True
                            )
                            #
                            print("guarado en cerro prieto ok")
  



                    #### en este sector viene la evaluacion de cerro prieto




                    ok_conforme = await conforme_collection.insert_one(validado_json)
                    #actualizar a cada proceso a estado 2
                    estado_dos = await base_collection.update_one({"fecha":notificacion_proceso['fecha']},{"$set":{"estado":2}})
                #procesar y actualizar proceso 
                proceso_json = {"imei":notificacion['imei'],"estado":1,"fecha_inicio":datetime.now(),"hasta":fecha_ok}
                ok_proceso = await proceso_collection.insert_one(proceso_json)
                if ultimo_validado is not None:
                    await _upsert_fleet_latest_termoking(notificacion['imei'], ultimo_validado)
        secuencia_notificacions.append(notificacion_procesos)
    res = {
        "status": "ok",
        "procesados": _tramas_procesadas,
        "dispositivos": len(notificacions),
        "limite": _limite,
        # No devolver secuencias completas (ahorra RAM con 300 IMEIs)
        "mensaje": f"Procesadas {_tramas_procesadas} tramas en {len(notificacions)} dispositivos",
    }
    return res
    
def procesar_cerro_prieto(trama):
    """
    Procesa una trama de datos y extrae información de diferentes sectores.
    Siempre retorna los 4 sectores, con None si no están presentes.
    
    Args:
        trama (str): String con la trama de datos a procesar
        
    Returns:
        dict: Diccionario con los datos procesados de cada sector, listo para MongoDB
    """
    # Inicializar el resultado con los 4 sectores obligatorios en None
    resultado = {
        "starcool_cerro_prieto": None,
        "atmosfera_controlada": None,
        "inyectores": None,
        "madurador": None
    }
    
    # Dividir la trama por '&' para obtener cada sector
    sectores = trama.split('&')
    
    for sector in sectores:
        if not sector:  # Saltar sectores vacíos
            continue
            
        # Procesar STARCOOL_CONSULTA
        if sector.startswith('STARCOOL_CONSULTA:'):
            datos_str = sector.replace('STARCOOL_CONSULTA:', '')
            valores = datos_str.split(',')
            starcool_data = {}
            
            for i, valor in enumerate(valores, 1):
                try:
                    # Intentar convertir a float, si falla mantener como string
                    starcool_data[f"st_{i}"] = float(valor)
                except ValueError:
                    starcool_data[f"st_{i}"] = valor
                    
            resultado["starcool_cerro_prieto"] = starcool_data
        
        # Procesar REEFER_QUEST
        elif sector.startswith('REEFER_QUEST:'):
            datos_str = sector.replace('REEFER_QUEST:', '')
            valores = datos_str.split(',')
            atmosfera_data = {}
            
            for i, valor in enumerate(valores, 1):
                try:
                    atmosfera_data[f"ac_{i}"] = float(valor)
                except ValueError:
                    atmosfera_data[f"ac_{i}"] = valor
                    
            resultado["atmosfera_controlada"] = atmosfera_data
        
        # Procesar INYECTOR
        elif sector.startswith('INYECTOR:'):
            datos_str = sector.replace('INYECTOR:', '')
            bloques = datos_str.split(',')
            inyector_data = {}
            
            # Procesar cada bloque
            for num_bloque, bloque in enumerate(bloques, 1):
                # Cada carácter del bloque es un dato individual
                for i, digito in enumerate(bloque, 1):
                    try:
                        inyector_data[f"in{num_bloque}_{i}"] = int(digito)
                    except ValueError:
                        inyector_data[f"in{num_bloque}_{i}"] = digito
                        
            resultado["inyectores"] = inyector_data
        
        # Procesar RIPENER
        elif sector.startswith('RIPENER:'):
            datos_str = sector.replace('RIPENER:', '')
            valores = datos_str.split(',')
            madurador_data = {}
            
            for i, valor in enumerate(valores, 1):
                try:
                    madurador_data[f"mad_{i}"] = float(valor)
                except ValueError:
                    madurador_data[f"mad_{i}"] = valor
                    
            resultado["madurador"] = madurador_data
    
    return resultado



async def buscar_imei(ztrack_data: dict) -> dict:
    conforme =str(ztrack_data['imei'])+"OK"
    conforme_collection = collection(bd_gene(conforme))

    imei =ztrack_data['imei']
    notificacion_procesos=[]
    async for notificacion_proceso in conforme_collection.find({"imei":ztrack_data['imei'] },{"_id":0,"set_point":1,
        "temp_supply_1":1,"return_air":1,"evaporation_coil":1,"ambient_air":1,"cargo_1_temp":1,"cargo_2_temp":1,"cargo_3_temp":1,
        "cargo_4_temp":1,"relative_humidity":1,"avl":1,"line_voltage":1,"co2_reading":1,"power_state":1,"set_point_co2":1,
        "ip":1,"device":1,"fecha":1}).sort({"fecha":-1}).limit(10):
        fecha_ok=notificacion_proceso['fecha']
        notificacion_procesos.append(notificacion_proceso)
    return notificacion_procesos


async def buscar_live(ztrack_data: dict) -> dict:
    conforme =str(ztrack_data['imei'])+"OK"
    conforme_collection = collection(bd_gene(conforme))
    res ="FAIL"
    imei =ztrack_data['imei']
    notificacion_procesos=[]
    async for notificacion_proceso in conforme_collection.find({"imei":ztrack_data['imei'] },{"_id":0,"set_point":1,
        "temp_supply_1":1,"return_air":1,"evaporation_coil":1,"ambient_air":1,"capacity_load":1,"cargo_1_temp":1,"cargo_2_temp":1,"cargo_3_temp":1,
        "cargo_4_temp":1,"relative_humidity":1,"co2_reading":1,"condensation_coil":1,"compress_coil_1":1,"avl":1,"line_voltage":1,"line_frequency":1,
        "consumption_ph_1":1,"consumption_ph_2":1,"consumption_ph_3":1,"evaporator_speed":1,"condenser_speed":1,"power_kwh":1,"alarm_present":1,
        "power_state":1,"device":1,"fecha":1}).sort({"fecha":-1}).limit(1):
        fecha_ok=notificacion_proceso['fecha']
        notificacion_procesos.append(notificacion_proceso)
    if notificacion_procesos:
        res = notificacion_procesos[0]
    return res

#insertar comandos al imei 
async def insertar_comando(ztrack_data: dict) -> dict:
    #control_collection = collection(bd_gene("control"))
    #capturar la hora 
    #ztrack_data['fecha_creacion'] = datetime.now()
    #AQUI SE GUARDA LA TRAMA 
    #notificacion = await control_collection.insert_one(ztrack_data)
    #if notificacion :
        #res = ztrack_data['imei']
    #else :
        #res="ERROR"
    #return res

    traer_id = []
    ids_collection = collection("ids")
    async for notificacion in ids_collection.find({"id":1},{"_id":0}):
        print(notificacion)
        traer_id.append(notificacion)
    print(traer_id)
    id_comando =  traer_id[0]['comando_id'] +1 if len(traer_id)!=0 else 1
    ztrack_data['id']=id_comando

    data_collection = collection(bd_gene("control"))
    fet =datetime.now()
    ztrack_data['fecha_creacion'] = fet
    #primero consultar si ya existe un comando pendiente 
    encontrado = await data_collection.find_one({"imei":ztrack_data['imei'],"estado":1},{"_id":0})
    if encontrado :
        return 0
    notificacion = await data_collection.insert_one(ztrack_data)
    updated_ids = await ids_collection.update_one(
        {"id": 1}, {"$set": {"comando_id":id_comando}}
    )
    new_notificacion = await data_collection.find_one({"_id": notificacion.inserted_id},{"_id":0})
    return new_notificacion


async def datos_totales(ztrack_data: dict) -> dict:
    conforme =str(ztrack_data['imei'])+"OK"
    conforme_collection = collection(bd_gene(conforme))

    imei =ztrack_data['imei']
    notificacion_procesos=[]
    async for notificacion_proceso in conforme_collection.find({"imei":ztrack_data['imei'] },{"_id":0,"set_point":1,
        "temp_supply_1":1,"return_air":1,"evaporation_coil":1,"ambient_air":1,"capacity_load":1,"cargo_1_temp":1,"cargo_2_temp":1,"cargo_3_temp":1,
        "cargo_4_temp":1,"relative_humidity":1,"co2_reading":1,"condensation_coil":1,"compress_coil_1":1,"avl":1,"line_voltage":1,"line_frequency":1,
        "consumption_ph_1":1,"consumption_ph_2":1,"consumption_ph_3":1,"evaporator_speed":1,"condenser_speed":1,"power_kwh":1,"alarm_present":1,
        "power_state":1,"device":1,"fecha":1}).sort({"fecha":-1}).limit(200):
        fecha_ok=notificacion_proceso['fecha']
        notificacion_procesos.append(notificacion_proceso)
    return notificacion_procesos


async def datos_general(ztrack_data: dict) -> dict:
    conforme =str(ztrack_data['imei'])
    conforme_collection = collection(bd_oficial(conforme))
    fecha_inicio = convertir_fecha_inicio(ztrack_data['start_date']) if ztrack_data['start_date'] else datetime.now() - timedelta(days=1)
    fecha_fin = convertir_fecha_fin(ztrack_data['end_date']) if ztrack_data['end_date'] else datetime.now()
    query = {"fecha": {"$gte": fecha_inicio, "$lte": fecha_fin},"imei":ztrack_data['imei'] }
  
    notificacion_procesos=[]
    async for notificacion_proceso in conforme_collection.find(query,{"_id":0}).sort({"fecha":-1}).limit(ztrack_data['limit']):
        #fecha_ok=notificacion_proceso['fecha']
        notificacion_proceso['date'] = notificacion_proceso['fecha']
        notificacion_procesos.append(notificacion_proceso)

    res = {
        "start_date": fecha_inicio,
        "end_date": fecha_fin,
        "limit": ztrack_data['limit'],
        "data": notificacion_procesos,
        "total_registration": len(notificacion_procesos)
    }
    return res


async def datos_totales_ok(ztrack_data: dict) -> dict:
    meses = obtener_meses_entre_fechas(ztrack_data['fecha_inicio'],ztrack_data['fecha_fin'])
    if len(meses)!=3 :
        return []
    else :
        filtros = generar_filtros_por_mes(meses[2],meses[0],meses[1])
        #mes_ok =meses[2]
        #mes_ok_2 =mes_ok[::-1]
        #print("----****")
        #print(mes_ok)
        #print("----****")
        #print(mes_ok_2)
        #print("----****")
        meses[2]=meses[2][::-1]
        filtros =filtros[::-1]
        if len(filtros)==0 :
            return [1]
        else :
            #print("***********")
            #print(filtros)
            #print("***********")
            notificacion_procesos=[]
            for index,f in enumerate(filtros):
                conforme =str(ztrack_data['imei'])+"OK"
                #print("-----------------")
                #print(meses[2])
                #print(f)
                #print(index)
                #print(meses[2][0])
                #print("-----------------")

                conforme_collection = collection(bd_gene_fecha(conforme,meses[2][index]))
                async for notificacion_proceso in conforme_collection.find(f,{"_id":0,"set_point":1,
                    "temp_supply_1":1,"return_air":1,"evaporation_coil":1,"ambient_air":1,"capacity_load":1,"cargo_1_temp":1,"cargo_2_temp":1,"cargo_3_temp":1,
                    "cargo_4_temp":1,"relative_humidity":1,"co2_reading":1,"condensation_coil":1,"compress_coil_1":1,"avl":1,"line_voltage":1,"line_frequency":1,
                    "consumption_ph_1":1,"consumption_ph_2":1,"consumption_ph_3":1,"evaporator_speed":1,"condenser_speed":1,"power_kwh":1,"alarm_present":1,
                    "power_state":1,"device":1,"fecha":1}).sort({"fecha":-1}):
                    #fecha_ok=notificacion_proceso['fecha']
                    notificacion_procesos.append(notificacion_proceso)
                    #notificacion_procesos.insert(0, notificacion_proceso)  # inserta al inicio
                #notificacion_procesos=notificacion_procesos.reverse()
            return notificacion_procesos

async def grafica_total_ok(ztrack_data: dict) -> dict:
    meses = obtener_meses_entre_fechas(ztrack_data['fecha_inicio'],ztrack_data['fecha_fin'])
    if len(meses)!=3 :
        return []
    else :
        filtros = generar_filtros_por_mes(meses[2],meses[0],meses[1])
        meses[2]=meses[2][::-1]
        filtros =filtros[::-1]
        if len(filtros)==0 :
            return [1]
        else :
            print("***********")
            print(filtros)
            print("***********")
            notificacion_procesos=[]
            set_point=[]
            temp_supply_1=[]
            return_air=[]
            evaporation_coil=[]
            ambient_air=[]
            capacity_load=[]
            cargo_1_temp=[]
            cargo_2_temp=[]
            cargo_3_temp=[]
            cargo_4_temp=[]
            relative_humidity=[]
            co2_reading=[]
            power_state=[]
            fecha =[]
            for index,f in enumerate(filtros):
                conforme =str(ztrack_data['imei'])+"OK"
                print("-----------------")
                print(meses[2])
                print(f)
                print(index)
                print(meses[2][index])
                print("-----------------")
                conforme_collection = collection(bd_gene_fecha(conforme,meses[2][index]))
                async for notificacion_proceso in conforme_collection.find(f,{"_id":0,"set_point":1,
                    "temp_supply_1":1,"return_air":1,"evaporation_coil":1,"ambient_air":1,"capacity_load":1,"cargo_1_temp":1,"cargo_2_temp":1,"cargo_3_temp":1,
                    "cargo_4_temp":1,"relative_humidity":1,"co2_reading":1,"power_state":1,"fecha":1}).sort({"fecha":-1}):
                    if notificacion_proceso.get('set_point', 0) and notificacion_proceso.get('temp_supply_1', 0) :
                        set_point.insert(0,procesar_temp(notificacion_proceso['set_point']))
                        temp_supply_1.insert(0,procesar_temp(notificacion_proceso['temp_supply_1']))
                        return_air.insert(0,procesar_temp(notificacion_proceso['return_air']))
                        evaporation_coil.insert(0,procesar_temp(notificacion_proceso['evaporation_coil']))
                        ambient_air.insert(0,procesar_temp(notificacion_proceso['ambient_air']))
                        capacity_load.insert(0,procesar_por(notificacion_proceso['capacity_load']))
                        cargo_1_temp.insert(0,procesar_temp(notificacion_proceso['cargo_1_temp']))
                        cargo_2_temp.insert(0,procesar_temp(notificacion_proceso['cargo_2_temp']))
                        cargo_3_temp.insert(0,procesar_temp(notificacion_proceso['cargo_3_temp']))
                        cargo_4_temp.insert(0,procesar_temp(notificacion_proceso['cargo_4_temp']))
                        relative_humidity.insert(0,procesar_por(notificacion_proceso['relative_humidity']))
                        co2_reading.insert(0,procesar_co2(notificacion_proceso['co2_reading']))
                        power_state.insert(0,notificacion_proceso['power_state'])
                        fecha.insert(0, notificacion_proceso['fecha'])

            notificacion_procesos={
                "set_point":set_point ,
                "temp_supply_1": temp_supply_1,
                "return_air": return_air,
                "evaporation_coil":evaporation_coil ,
                "ambient_air": ambient_air,
                "capacity_load":capacity_load ,
                "cargo_1_temp": cargo_1_temp,
                "cargo_2_temp": cargo_2_temp,
                "cargo_3_temp": cargo_3_temp,
                "cargo_4_temp": cargo_4_temp,
                "relative_humidity": relative_humidity,
                "co2_reading": co2_reading,
                "power_state": power_state,
                "fecha":fecha

            }
        return notificacion_procesos

def procesar_por(dato):
    try :
        dato =float(dato)
        if dato>0 and dato<101 :
            res = dato
        else:
            res =None
    except :
        res =None
    return res

def procesar_co2(dato):
    try :
        dato =float(dato)
        if dato>0 and dato<20 :
            res = dato
        else:
            res =None
    except :
        res =None
    return res

def procesar_temp(dato):
    if isinstance(dato, str):
        try:
            dato = float(dato)
        except ValueError:
            return None
    else:
        try:
            dato = float(dato)
        except (ValueError, TypeError):
            return None
    if -50 < dato < 130:
        return dato
    else:
        return None
    
def procesar_dato(dato, min_temp, max_temp=1000000000):
    try:
        min_temp = float(min_temp)
        max_temp = float(max_temp)
        dato = float(dato)
    except (ValueError, TypeError):
        return None
    if min_temp <= dato <= max_temp:
        return dato
    else:
        return None

def validar_valor(json_data, clave,min_temp, max_temp=1000000000):

    valor = json_data.get(clave, None)
    if valor is None:
        return None
    try:
        min_temp = float(min_temp)
        max_temp = float(max_temp)
        valor = float(valor)
    except (ValueError, TypeError):
        return None
    if min_temp <= valor <= max_temp:
        return valor
    else:
        return None

def detectar_errores(etiquetas, datos):
    resultado = {}
    for etiqueta in etiquetas:
        valor = datos.get(etiqueta)
        if isinstance(valor, str) and "E" in valor:
            resultado[etiqueta] = valor
        elif valor is None:
            resultado[etiqueta] = "E100"
    return resultado
def estructura_termoking(json_validar):
    json_ok = {
        "temp_supply_1": validar_valor(json_validar,"temp_supply_1",-50,130),
        "temp_supply_2": validar_valor(json_validar,"temp_supply_2",-50,130),
        "return_air": validar_valor(json_validar,"return_air",-50,130),
        "evaporation_coil": validar_valor(json_validar,"evaporation_coil",-50,130),
        "condensation_coil": validar_valor(json_validar,"condensation_coil",-50,130),
        "compress_coil_1": validar_valor(json_validar,"compress_coil_1",-50,130),
        "compress_coil_2": validar_valor(json_validar,"compress_coil_2",-50,130),
        "ambient_air": validar_valor(json_validar,"ambient_air",-50,130),
        "cargo_1_temp": validar_valor(json_validar,"cargo_1_temp",-50,130),
        "cargo_2_temp": validar_valor(json_validar,"cargo_2_temp",-50,130),
        "cargo_3_temp": validar_valor(json_validar,"cargo_3_temp",-50,130),
        "cargo_4_temp": validar_valor(json_validar,"cargo_4_temp",-50,130),
        "relative_humidity": validar_valor(json_validar,"relative_humidity",0,100),
        "avl": validar_valor(json_validar,"avl",0,250),
        "suction_pressure": validar_valor(json_validar,"suction_pressure",-0),
        "discharge_pressure": validar_valor(json_validar,"discharge_pressure",0),
        "line_voltage": validar_valor(json_validar,"line_voltage",0,500),
        "line_frequency": validar_valor(json_validar,"line_frequency",0,100),
        "consumption_ph_1": validar_valor(json_validar,"consumption_ph_1",0,100),
        "consumption_ph_2": validar_valor(json_validar,"consumption_ph_2",0,100),
        "consumption_ph_3": validar_valor(json_validar,"consumption_ph_3",0,100),
        "co2_reading": validar_valor(json_validar,"co2_reading",0,22),
        "o2_reading": validar_valor(json_validar,"o2_reading",0,22),
        "evaporator_speed": validar_valor(json_validar,"evaporator_speed",-50,130),
        "condenser_speed": validar_valor(json_validar,"condenser_speed",-50,130),
        "battery_voltage": validar_valor(json_validar,"battery_voltage",-50,130),
        "power_kwh":validar_valor(json_validar,"power_kwh",0),
        "power_trip_reading": validar_valor(json_validar,"power_trip_reading",0),
        "power_trip_duration": validar_valor(json_validar,"power_trip_duration",0),
        "suction_temp": validar_valor(json_validar,"suction_temp",-50,130),
        "discharge_temp": validar_valor(json_validar,"discharge_temp",-50,130),
        "supply_air_temp": validar_valor(json_validar,"supply_air_temp",-50,130),
        "return_air_temp": validar_valor(json_validar,"return_air_temp",-50,130),
        "dl_battery_temp": validar_valor(json_validar,"dl_battery_temp",-50,130),
        "dl_battery_charge": validar_valor(json_validar,"dl_battery_charge",0),
        "power_consumption": validar_valor(json_validar,"power_consumption",0),
        "power_consumption_avg": validar_valor(json_validar,"power_consumption_avg",0),
        "suction_pressure_2": validar_valor(json_validar,"suction_pressure_2",0),
        "suction_temp_2": validar_valor(json_validar,"suction_temp_2",-50,130),
        "alarm_present": validar_valor(json_validar,"alarm_present",0,100),
        "set_point": validar_valor(json_validar,"set_point",-50,130),
        "capacity_load": validar_valor(json_validar,"capacity_load",0,100),
        "power_state": validar_valor(json_validar,"power_state",0,2),
        "controlling_mode": validar_valor(json_validar,"controlling_mode",0,10),
        "humidity_control": validar_valor(json_validar,"humidity_control",0,2),
        "humidity_set_point": validar_valor(json_validar,"humidity_set_point",0,100),
        "fresh_air_ex_mode": validar_valor(json_validar,"fresh_air_ex_mode",0,3),
        "fresh_air_ex_rate": validar_valor(json_validar,"fresh_air_ex_rate",0),
        "fresh_air_ex_delay": validar_valor(json_validar,"fresh_air_ex_delay",0),
        "set_point_o2": validar_valor(json_validar,"set_point_o2",0,22),
        "set_point_co2": validar_valor(json_validar,"set_point_co2",0,22),
        "defrost_term_temp": validar_valor(json_validar,"defrost_term_temp",-50,130),
        "defrost_interval": validar_valor(json_validar,"defrost_interval",0,24),
        "water_cooled_conde": validar_valor(json_validar,"water_cooled_conde",0,2),
        "usda_trip": validar_valor(json_validar,"usda_trip",0,2),
        "evaporator_exp_valve": validar_valor(json_validar,"evaporator_exp_valve",0),
        "suction_mod_valve": validar_valor(json_validar,"suction_mod_valve",0),
        "hot_gas_valve": validar_valor(json_validar,"hot_gas_valve",0),
        "economizer_valve": validar_valor(json_validar,"economizer_valve",0),
        #agregar el etileno
        "sp_ethyleno": validar_valor(json_validar,"sp_ethyleno",0,300),
        "stateProcess": str(validar_valor(json_validar,"stateProcess",0,300)),
        "inyeccion_hora": validar_valor(json_validar,"inyeccion_hora",0,300),
        "ethylene": validar_valor(json_validar,"ethylene",0,350),
            #d["sp_ethyleno"] = d.get("sp_ethyleno") if d.get("sp_ethyleno") is not None else None
            #d["stateProcess"] = d.get("stateProcess") if d.get("stateProcess") is not None else None
            #d["inyeccion_hora"] = d.get("inyeccion_hora") if d.get("inyeccion_hora") is not None else None
            #d["ethylene"] = d.get("ethylene") if d.get("ethylene") is not None else None
        #agregar alarmas :
        "numero_alarma": validar_valor(json_validar,"numero_alarma",0,11),
        "alarma_01": validar_valor(json_validar,"alarma_01",0,300),
        "alarma_02": validar_valor(json_validar,"alarma_02",0,300),
        "alarma_03": validar_valor(json_validar,"alarma_03",0,300),
        "alarma_04": validar_valor(json_validar,"alarma_04",0,300),
        "alarma_05": validar_valor(json_validar,"alarma_05",0,300),
        "alarma_06": validar_valor(json_validar,"alarma_06",0,300),
        "alarma_07": validar_valor(json_validar,"alarma_07",0,300),
        "alarma_08": validar_valor(json_validar,"alarma_08",0,300),
        "alarma_09": validar_valor(json_validar,"alarma_09",0,300),
        "alarma_10": validar_valor(json_validar,"alarma_10",0,300),
        "lecturas_erradas" : detectar_errores(conjunto_etiquetas,json_validar),
        "imei": json_validar['imei'],
        "ip": json_validar['ip'],
        "device": json_validar['device'],
        "fecha": json_validar['fecha']
    }
    return json_ok

def json_serial(obj):
    """Función para serializar datetime"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError("Tipo no serializable")


def decision_datos_2(datos, rango_dias ,ultimo_guardado=None ):
    if rango_dias <= 6:
        intervalo = 5  # minutos
        tolerancia = 0.05  # 5%
    elif 6 < rango_dias <= 24:
        intervalo = 20  # minutos
        tolerancia = 0.15  # 15%
    else:
        intervalo = 60  # minutos
        tolerancia = 0.30  # 30%
    resultado = []
    urll ="http://161.132.206.104:9112/Madurador/TestIntegracion/"
    headers = {
    'Content-Type': 'application/json'
    }

    #print("------------")
    #print("---ESQUEMA---")
    #print(rango_dias)
    #print(intervalo)
    #print(tolerancia)
    #print("---FIN ESQUEMA ---")
    for d in datos:
        d=estructura_termoking(d)

        if(d['imei']=="867858039011138") :
            d['created_at']=d['fecha']
            d['telemetria_id']=15056
            d['sp_ethyleno']=None
            d['stateProcess']=None
            d['inyeccion_pwm']=None
            d['inyeccion_hora']=None
            d['longitud']=None
            d['latitud']=None
            d['ethylene']=None
            json_ok_ok ={                    
                "ultima_fecha": d['created_at'].strftime("%Y-%m-%d %H:%M:%S"),
                "fecha": d['created_at'].strftime("%Y-%m-%d %H:%M:%S"),
                "set_point": d['set_point'],
                "return_air": d['return_air'],
                "temp_supply_1": d['temp_supply_1'],
                "ambient_air": d['ambient_air'],
                "relative_humidity": d['relative_humidity'],
                "avl": d['avl'],
                "inyeccion_pwm": d['inyeccion_pwm'],
                "inyeccion_hora": d['inyeccion_hora'],
                "ethylene": d['ethylene'],
                "set_point_co2": d['set_point_co2'],
                "co2_reading": d['co2_reading'],
                "humidity_set_point": d['humidity_set_point'],
                "sp_ethyleno": d['sp_ethyleno'],
                "compress_coil_1": d['compress_coil_1'],
                "power_state": d['power_state'],
                "evaporation_coil": d['evaporation_coil'],
                "controlling_mode": d['controlling_mode'],
                "stateProcess": d['stateProcess'],
                "cargo_1_temp": d['cargo_1_temp'],
                "cargo_2_temp": d['cargo_2_temp'],
                "cargo_3_temp": d['cargo_3_temp'],
                "cargo_4_temp": d['cargo_4_temp'],
                "fresh_air_ex_mode": d['fresh_air_ex_mode'],
                "telemetria_id": d['telemetria_id']
            }
            url2 ="http://161.132.206.104:9010/contenedores/actualizar_data"
            headers_3 = {
            'Content-Type': 'application/json'
            }
            print("hhhhhhhhhhh")
            print(json_ok_ok)
            print("hhhhhhhhhhh")

            #json_str = json.dumps(json_ok_ok, default=str)
            response1 = requests.post(url2, headers=headers_3, json=json_ok_ok)
            print(response1.status_code)
            print(response1.text)

        
        if(d['imei']=="868428046606400") :
            d['created_at']=d['fecha']
            d['telemetria_id']=15681
            d['sp_ethyleno']=None
            d['stateProcess']=None
            d['inyeccion_pwm']=None
            d['inyeccion_hora']=None
            d['longitud']=None
            d['latitud']=None
            d['ethylene']=None
            json_ok_ok ={                    
                "ultima_fecha": d['created_at'].strftime("%Y-%m-%d %H:%M:%S"),
                "fecha": d['created_at'].strftime("%Y-%m-%d %H:%M:%S"),
                "set_point": d['set_point'],
                "return_air": d['return_air'],
                "temp_supply_1": d['temp_supply_1'],
                "ambient_air": d['ambient_air'],
                "relative_humidity": d['relative_humidity'],
                "avl": d['avl'],
                "inyeccion_pwm": d['inyeccion_pwm'],
                "inyeccion_hora": d['inyeccion_hora'],
                "ethylene": d['ethylene'],
                "set_point_co2": d['set_point_co2'],
                "co2_reading": d['co2_reading'],
                "humidity_set_point": d['humidity_set_point'],
                "sp_ethyleno": d['sp_ethyleno'],
                "compress_coil_1": d['compress_coil_1'],
                "power_state": d['power_state'],
                "evaporation_coil": d['evaporation_coil'],
                "controlling_mode": d['controlling_mode'],
                "stateProcess": d['stateProcess'],
                "cargo_1_temp": d['cargo_1_temp'],
                "cargo_2_temp": d['cargo_2_temp'],
                "cargo_3_temp": d['cargo_3_temp'],
                "cargo_4_temp": d['cargo_4_temp'],
                "fresh_air_ex_mode": d['fresh_air_ex_mode'],
                "condensation_coil":d['condensation_coil'],
                "humidity_control" :d['humidity_control'],
                "alarm_present":d['alarm_present'],
                "capacity_load" :d['capacity_load'],
                "telemetria_id": d['telemetria_id']
            }
            url2 ="http://161.132.206.104:9010/contenedores/actualizar_data"
            headers_3 = {
            'Content-Type': 'application/json'
            }
            print("hhhhhhhhhhh")
            print(json_ok_ok)
            print("hhhhhhhhhhh")

            #json_str = json.dumps(json_ok_ok, default=str)
            response1 = requests.post(url2, headers=headers_3, json=json_ok_ok)
            print(response1.status_code)
            print(response1.text)

        if(d['imei']=="867372054388405") :
            d['created_at']=d['fecha']
            d['telemetria_id']=15689
            d['sp_ethyleno']=None
            d['stateProcess']=None
            d['inyeccion_pwm']=None
            d['inyeccion_hora']=None
            d['longitud']=None
            d['latitud']=None
            d['ethylene']=None
            json_ok_ok ={                    
                "ultima_fecha": d['created_at'].strftime("%Y-%m-%d %H:%M:%S"),
                "fecha": d['created_at'].strftime("%Y-%m-%d %H:%M:%S"),
                "set_point": d['set_point'],
                "return_air": d['return_air'],
                "temp_supply_1": d['temp_supply_1'],
                "ambient_air": d['ambient_air'],
                "relative_humidity": d['relative_humidity'],
                "avl": d['avl'],
                "inyeccion_pwm": d['inyeccion_pwm'],
                "inyeccion_hora": d['inyeccion_hora'],
                "ethylene": d['ethylene'],
                "set_point_co2": d['set_point_co2'],
                "co2_reading": d['co2_reading'],
                "humidity_set_point": d['humidity_set_point'],
                "sp_ethyleno": d['sp_ethyleno'],
                "compress_coil_1": d['compress_coil_1'],
                "power_state": d['power_state'],
                "evaporation_coil": d['evaporation_coil'],
                "controlling_mode": d['controlling_mode'],
                "stateProcess": d['stateProcess'],
                "cargo_1_temp": d['cargo_1_temp'],
                "cargo_2_temp": d['cargo_2_temp'],
                "cargo_3_temp": d['cargo_3_temp'],
                "cargo_4_temp": d['cargo_4_temp'],
                "fresh_air_ex_mode": d['fresh_air_ex_mode'],
                "condensation_coil":d['condensation_coil'],
                "humidity_control" :d['humidity_control'],
                "alarm_present":d['alarm_present'],
                "capacity_load" :d['capacity_load'],
                "telemetria_id": d['telemetria_id']
            }
            url2 ="http://161.132.206.104:9010/contenedores/actualizar_data"
            headers_3 = {
            'Content-Type': 'application/json'
            }
            print("hhhhhhhhhhh")
            print(json_ok_ok)
            print("hhhhhhhhhhh")

            #json_str = json.dumps(json_ok_ok, default=str)
            response1 = requests.post(url2, headers=headers_3, json=json_ok_ok)
            print(response1.status_code)
            print(response1.text)

        if(d['imei']=="866782045355159") :
            d['created_at']=d['fecha']
            d['telemetria_id']=15690
            d['sp_ethyleno']=None
            d['stateProcess']=None
            d['inyeccion_pwm']=None
            d['inyeccion_hora']=None
            d['longitud']=None
            d['latitud']=None
            d['ethylene']=None
            json_ok_ok ={                    
                "ultima_fecha": d['created_at'].strftime("%Y-%m-%d %H:%M:%S"),
                "fecha": d['created_at'].strftime("%Y-%m-%d %H:%M:%S"),
                "set_point": d['set_point'],
                "return_air": d['return_air'],
                "temp_supply_1": d['temp_supply_1'],
                "ambient_air": d['ambient_air'],
                "relative_humidity": d['relative_humidity'],
                "avl": d['avl'],
                "inyeccion_pwm": d['inyeccion_pwm'],
                "inyeccion_hora": d['inyeccion_hora'],
                "ethylene": d['ethylene'],
                "set_point_co2": d['set_point_co2'],
                "co2_reading": d['co2_reading'],
                "humidity_set_point": d['humidity_set_point'],
                "sp_ethyleno": d['sp_ethyleno'],
                "compress_coil_1": d['compress_coil_1'],
                "power_state": d['power_state'],
                "evaporation_coil": d['evaporation_coil'],
                "controlling_mode": d['controlling_mode'],
                "stateProcess": d['stateProcess'],
                "cargo_1_temp": d['cargo_1_temp'],
                "cargo_2_temp": d['cargo_2_temp'],
                "cargo_3_temp": d['cargo_3_temp'],
                "cargo_4_temp": d['cargo_4_temp'],
                "fresh_air_ex_mode": d['fresh_air_ex_mode'],
                "condensation_coil":d['condensation_coil'],
                "humidity_control" :d['humidity_control'],
                "alarm_present":d['alarm_present'],
                "capacity_load" :d['capacity_load'],
                "telemetria_id": d['telemetria_id']
            }
            url2 ="http://161.132.206.104:9010/contenedores/actualizar_data"
            headers_3 = {
            'Content-Type': 'application/json'
            }
            print("hhhhhhhhhhh")
            print(json_ok_ok)
            print("hhhhhhhhhhh")

            #json_str = json.dumps(json_ok_ok, default=str)
            response1 = requests.post(url2, headers=headers_3, json=json_ok_ok)
            print(response1.status_code)
            print(response1.text)

        if(d['imei']=="860389053575888") :
            d['created_at']=d['fecha']
            d['telemetria_id']=15691
            d['sp_ethyleno']=None
            d['stateProcess']=None
            d['inyeccion_pwm']=None
            d['inyeccion_hora']=None
            d['longitud']=None
            d['latitud']=None
            d['ethylene']=None
            json_ok_ok ={                    
                "ultima_fecha": d['created_at'].strftime("%Y-%m-%d %H:%M:%S"),
                "fecha": d['created_at'].strftime("%Y-%m-%d %H:%M:%S"),
                "set_point": d['set_point'],
                "return_air": d['return_air'],
                "temp_supply_1": d['temp_supply_1'],
                "ambient_air": d['ambient_air'],
                "relative_humidity": d['relative_humidity'],
                "avl": d['avl'],
                "inyeccion_pwm": d['inyeccion_pwm'],
                "inyeccion_hora": d['inyeccion_hora'],
                "ethylene": d['ethylene'],
                "set_point_co2": d['set_point_co2'],
                "co2_reading": d['co2_reading'],
                "humidity_set_point": d['humidity_set_point'],
                "sp_ethyleno": d['sp_ethyleno'],
                "compress_coil_1": d['compress_coil_1'],
                "power_state": d['power_state'],
                "evaporation_coil": d['evaporation_coil'],
                "controlling_mode": d['controlling_mode'],
                "stateProcess": d['stateProcess'],
                "cargo_1_temp": d['cargo_1_temp'],
                "cargo_2_temp": d['cargo_2_temp'],
                "cargo_3_temp": d['cargo_3_temp'],
                "cargo_4_temp": d['cargo_4_temp'],
                "fresh_air_ex_mode": d['fresh_air_ex_mode'],
                "condensation_coil":d['condensation_coil'],
                "humidity_control" :d['humidity_control'],
                "alarm_present":d['alarm_present'],
                "capacity_load" :d['capacity_load'],
                "telemetria_id": d['telemetria_id']
            }
            url2 ="http://161.132.206.104:9010/contenedores/actualizar_data"
            headers_3 = {
            'Content-Type': 'application/json'
            }
            print("hhhhhhhhhhh")
            print(json_ok_ok)
            print("hhhhhhhhhhh")

            #json_str = json.dumps(json_ok_ok, default=str)
            response1 = requests.post(url2, headers=headers_3, json=json_ok_ok)
            print(response1.status_code)
            print(response1.text)


        #print("*****dato a procesar ----------")
        #print(d)
        if ultimo_guardado is None  :
            if d['set_point']is None  and d['return_air']is None :
                ultimo_guardado = None
            else :
                ultimo_guardado={
                    "set_point" :d['set_point'],
                    "return_air" :d['return_air'],
                    "temp_supply_1" :d['temp_supply_1'],
                    "evaporation_coil" :d['evaporation_coil'],
                    "set_point" :d['set_point'],
                    "fecha":d["fecha"]        
                }
                #resultado.append(d['fecha'])
                if(d['imei']=="865674031132489") :
                    d['created_at']=d['fecha']
                    d['telemetria_id']=15575
                    d['sp_ethyleno']=None
                    d['stateProcess']=None
                    d['inyeccion_pwm']=None
                    d['longitud']=None
                    d['latitud']=None
                    d['ethylene']=None
                    print("sssssssss")
                    print(d['fecha'])
                    x1=d.copy()
                    x1['created_at']=x1['created_at'].isoformat()
                    x1['fecha']=x1['fecha'].isoformat()
                    print(d['fecha'])
                    response = requests.post(urll, headers=headers, json=x1)
                    print(response.status_code)
                    print(response.text)

                if(d['imei']=="867858038958891") :
                    d['created_at']=d['fecha']
                    d['telemetria_id']=15580
                    d['sp_ethyleno']=None
                    d['stateProcess']=None
                    d['inyeccion_pwm']=None
                    d['longitud']=None
                    d['latitud']=None
                    d['ethylene']=None
                    print("sssssssss")
                    print(d['fecha'])
                    x1=d.copy()
                    x1['created_at']=x1['created_at'].isoformat()
                    x1['fecha']=x1['fecha'].isoformat()
                    print(d['fecha'])
                    response = requests.post(urll, headers=headers, json=x1)
                    print(response.status_code)
                    print(response.text)

                if(d['imei']=="867856033995967") :
                    d['created_at']=d['fecha']
                    d['telemetria_id']=15583
                    d['sp_ethyleno']=None
                    d['stateProcess']=None
                    d['inyeccion_pwm']=None
                    d['longitud']=None
                    d['latitud']=None
                    d['ethylene']=None
                    print("sssssssss")
                    print(d['fecha'])
                    x1=d.copy()
                    x1['created_at']=x1['created_at'].isoformat()
                    x1['fecha']=x1['fecha'].isoformat()
                    print(d['fecha'])
                    response = requests.post(urll, headers=headers, json=x1)
                    print(response.status_code)
                    print(response.text)

                if(d['imei']=="867858039922508") :
                    d['created_at']=d['fecha']
                    d['telemetria_id']=15592
                    d['sp_ethyleno']=None
                    d['stateProcess']=None
                    d['inyeccion_pwm']=None
                    d['longitud']=None
                    d['latitud']=None
                    d['ethylene']=None
                    print("sssssssss")
                    print(d['fecha'])
                    x1=d.copy()
                    x1['created_at']=x1['created_at'].isoformat()
                    x1['fecha']=x1['fecha'].isoformat()
                    print(d['fecha'])
                    response = requests.post(urll, headers=headers, json=x1)
                    print(response.status_code)
                    print(response.text)
                if(d['imei']=="863576045261372") :
                    d['created_at']=d['fecha']
                    d['telemetria_id']=15605
                    d['sp_ethyleno']=None
                    d['stateProcess']=None
                    d['inyeccion_pwm']=None
                    d['longitud']=None
                    d['latitud']=None
                    d['ethylene']=None
                    print("sssssssss")
                    print(d['fecha'])
                    x1=d.copy()
                    x1['created_at']=x1['created_at'].isoformat()
                    x1['fecha']=x1['fecha'].isoformat()
                    print(d['fecha'])
                    response = requests.post(urll, headers=headers, json=x1)
                    print(response.status_code)
                    print(response.text)
                if(d['imei']=="867858039011138") :
                    d['created_at']=d['fecha']
                    d['telemetria_id']=15056
                    d['sp_ethyleno']=None
                    d['stateProcess']=None
                    d['inyeccion_pwm']=None
                    d['longitud']=None
                    d['latitud']=None
                    d['ethylene']=None
                    print("sssssssss")
                    print(d['fecha'])
                    x1=d.copy()
                    x1['created_at']=x1['created_at'].isoformat()
                    x1['fecha']=x1['fecha'].isoformat()
                    print(d['fecha'])
                    response = requests.post(urll, headers=headers, json=x1)
                    print(response.status_code)
                    print(response.text)

                if(d['imei']=="868428046606400") :
                    d['created_at']=d['fecha']
                    d['telemetria_id']=15681
                    d['sp_ethyleno']=None
                    d['stateProcess']=None
                    d['inyeccion_pwm']=None
                    d['longitud']=None
                    d['latitud']=None
                    d['ethylene']=None
                    print("sssssssss")
                    print(d['fecha'])
                    x1=d.copy()
                    x1['created_at']=x1['created_at'].isoformat()
                    x1['fecha']=x1['fecha'].isoformat()
                    print(d['fecha'])
                    response = requests.post(urll, headers=headers, json=x1)
                    print(response.status_code)
                    print(response.text)
                if(d['imei']=="867372054388405") :
                    d['created_at']=d['fecha']
                    d['telemetria_id']=15689
                    d['sp_ethyleno']=None
                    d['stateProcess']=None
                    d['inyeccion_pwm']=None
                    d['longitud']=None
                    d['latitud']=None
                    d['ethylene']=None
                    print("sssssssss")
                    print(d['fecha'])
                    x1=d.copy()
                    x1['created_at']=x1['created_at'].isoformat()
                    x1['fecha']=x1['fecha'].isoformat()
                    print(d['fecha'])
                    response = requests.post(urll, headers=headers, json=x1)
                    print(response.status_code)
                    print(response.text)
                if(d['imei']=="866782045355159") :
                    d['created_at']=d['fecha']
                    d['telemetria_id']=15690
                    d['sp_ethyleno']=None
                    d['stateProcess']=None
                    d['inyeccion_pwm']=None
                    d['longitud']=None
                    d['latitud']=None
                    d['ethylene']=None
                    print("sssssssss")
                    print(d['fecha'])
                    x1=d.copy()
                    x1['created_at']=x1['created_at'].isoformat()
                    x1['fecha']=x1['fecha'].isoformat()
                    print(d['fecha'])
                    response = requests.post(urll, headers=headers, json=x1)
                    print(response.status_code)
                    print(response.text)
                if(d['imei']=="860389053575888") :
                    d['created_at']=d['fecha']
                    d['telemetria_id']=15691
                    d['sp_ethyleno']=None
                    d['stateProcess']=None
                    d['inyeccion_pwm']=None
                    d['longitud']=None
                    d['latitud']=None
                    d['ethylene']=None
                    print("sssssssss")
                    print(d['fecha'])
                    x1=d.copy()
                    x1['created_at']=x1['created_at'].isoformat()
                    x1['fecha']=x1['fecha'].isoformat()
                    print(d['fecha'])
                    response = requests.post(urll, headers=headers, json=x1)
                    print(response.status_code)
                    print(response.text)
                resultado.append(d)
        else :
            if ultimo_guardado['set_point'] and ultimo_guardado['return_air']:

                if  d['set_point']is None  or  d['return_air']is None :
                    ultimo_guardado = ultimo_guardado
                else :
                    print("SDDDdddddddddddddd")
                    print(ultimo_guardado["fecha"])
                    tiempo_diferencia = (d["fecha"] - ultimo_guardado["fecha"]).total_seconds() / 60
                    if d['temp_supply_1']is None  or  d['evaporation_coil']is None  or ultimo_guardado['evaporation_coil']is None  or ultimo_guardado['temp_supply_1']is None :
                        variacion = max(
                            abs(d["set_point"] - ultimo_guardado["set_point"]) / abs(ultimo_guardado["set_point"] or 1),
                            abs(d["return_air"] - ultimo_guardado["return_air"]) / abs(ultimo_guardado["return_air"] or 1),
                        )
                    else :
                        variacion = max(
                            abs(d["set_point"] - ultimo_guardado["set_point"]) / abs(ultimo_guardado["set_point"] or 1),
                            abs(d["return_air"] - ultimo_guardado["return_air"]) / abs(ultimo_guardado["return_air"] or 1),
                            abs(d["temp_supply_1"] - ultimo_guardado["temp_supply_1"]) / abs(ultimo_guardado["temp_supply_1"] or 1),
                            abs(d["evaporation_coil"] - ultimo_guardado["evaporation_coil"]) / abs(ultimo_guardado["evaporation_coil"] or 1),
                        )

                    if tiempo_diferencia >= intervalo or variacion > tolerancia:
                        #resultado.append(d['fecha'])
                        if(d['imei']=="865674031132489") :
                            d['created_at']=d['fecha']
                            d['telemetria_id']=15575
                            d['sp_ethyleno']=None
                            d['stateProcess']=None
                            d['inyeccion_pwm']=None
                            d['longitud']=None
                            d['latitud']=None
                            d['ethylene']=None
                            print("sssssssss")
                            print(d['fecha'])
                            x1=d.copy()
                            x1['created_at']=x1['created_at'].isoformat()
                            x1['fecha']=x1['fecha'].isoformat()
                            print(d['fecha'])
                            response = requests.post(urll, headers=headers, json=x1)
                            print(response.status_code)
                            print(response.text)

                        if(d['imei']=="867858038958891") :
                            d['created_at']=d['fecha']
                            d['telemetria_id']=15580
                            d['sp_ethyleno']=None
                            d['stateProcess']=None
                            d['inyeccion_pwm']=None
                            d['longitud']=None
                            d['latitud']=None
                            d['ethylene']=None
                            print("sssssssss")
                            print(d['fecha'])
                            x1=d.copy()
                            x1['created_at']=x1['created_at'].isoformat()
                            x1['fecha']=x1['fecha'].isoformat()
                            print(d['fecha'])
                            response = requests.post(urll, headers=headers, json=x1)
                            print(response.status_code)
                            print(response.text)
                        if(d['imei']=="867856033995967") :
                            d['created_at']=d['fecha']
                            d['telemetria_id']=15583
                            d['sp_ethyleno']=None
                            d['stateProcess']=None
                            d['inyeccion_pwm']=None
                            d['longitud']=None
                            d['latitud']=None
                            d['ethylene']=None
                            print("sssssssss")
                            print(d['fecha'])
                            x1=d.copy()
                            x1['created_at']=x1['created_at'].isoformat()
                            x1['fecha']=x1['fecha'].isoformat()
                            print(d['fecha'])
                            response = requests.post(urll, headers=headers, json=x1)
                            print(response.status_code)
                            print(response.text)

                        if(d['imei']=="867858039922508") :
                            d['created_at']=d['fecha']
                            d['telemetria_id']=15592
                            d['sp_ethyleno']=None
                            d['stateProcess']=None
                            d['inyeccion_pwm']=None
                            d['longitud']=None
                            d['latitud']=None
                            d['ethylene']=None
                            print("sssssssss")
                            print(d['fecha'])
                            x1=d.copy()
                            x1['created_at']=x1['created_at'].isoformat()
                            x1['fecha']=x1['fecha'].isoformat()
                            print(d['fecha'])
                            response = requests.post(urll, headers=headers, json=x1)
                            print(response.status_code)
                            print(response.text)
                        
                        if(d['imei']=="863576045261372") :
                            d['created_at']=d['fecha']
                            d['telemetria_id']=15605
                            d['sp_ethyleno']=None
                            d['stateProcess']=None
                            d['inyeccion_pwm']=None
                            d['longitud']=None
                            d['latitud']=None
                            d['ethylene']=None
                            print("sssssssss")
                            print(d['fecha'])
                            x1=d.copy()
                            x1['created_at']=x1['created_at'].isoformat()
                            x1['fecha']=x1['fecha'].isoformat()
                            print(d['fecha'])
                            response = requests.post(urll, headers=headers, json=x1)
                            print(response.status_code)
                            print(response.text)
                        if(d['imei']=="867858039011138") :
                            d['created_at']=d['fecha']
                            d['telemetria_id']=15056
                            d['sp_ethyleno']=None
                            d['stateProcess']=None
                            d['inyeccion_pwm']=None
                            d['longitud']=None
                            d['latitud']=None
                            d['ethylene']=None
                            print("sssssssss")
                            print(d['fecha'])
                            x1=d.copy()
                            x1['created_at']=x1['created_at'].isoformat()
                            x1['fecha']=x1['fecha'].isoformat()
                            print(d['fecha'])
                            response = requests.post(urll, headers=headers, json=x1)
                            print(response.status_code)
                            print(response.text)
                        if(d['imei']=="868428046606400") :
                            d['created_at']=d['fecha']
                            d['telemetria_id']=15681
                            d['sp_ethyleno']=None
                            d['stateProcess']=None
                            d['inyeccion_pwm']=None
                            d['longitud']=None
                            d['latitud']=None
                            d['ethylene']=None
                            print("sssssssss")
                            print(d['fecha'])
                            x1=d.copy()
                            x1['created_at']=x1['created_at'].isoformat()
                            x1['fecha']=x1['fecha'].isoformat()
                            print(d['fecha'])
                            response = requests.post(urll, headers=headers, json=x1)
                            print(response.status_code)
                            print(response.text)

                        if(d['imei']=="867372054388405") :
                            d['created_at']=d['fecha']
                            d['telemetria_id']=15689
                            d['sp_ethyleno']=None
                            d['stateProcess']=None
                            d['inyeccion_pwm']=None
                            d['longitud']=None
                            d['latitud']=None
                            d['ethylene']=None
                            print("sssssssss")
                            print(d['fecha'])
                            x1=d.copy()
                            x1['created_at']=x1['created_at'].isoformat()
                            x1['fecha']=x1['fecha'].isoformat()
                            print(d['fecha'])
                            response = requests.post(urll, headers=headers, json=x1)
                            print(response.status_code)
                            print(response.text)
                        if(d['imei']=="866782045355159") :
                            d['created_at']=d['fecha']
                            d['telemetria_id']=15690
                            d['sp_ethyleno']=None
                            d['stateProcess']=None
                            d['inyeccion_pwm']=None
                            d['longitud']=None
                            d['latitud']=None
                            d['ethylene']=None
                            print("sssssssss")
                            print(d['fecha'])
                            x1=d.copy()
                            x1['created_at']=x1['created_at'].isoformat()
                            x1['fecha']=x1['fecha'].isoformat()
                            print(d['fecha'])
                            response = requests.post(urll, headers=headers, json=x1)
                            print(response.status_code)
                            print(response.text)
                        if(d['imei']=="860389053575888") :
                            d['created_at']=d['fecha']
                            d['telemetria_id']=15691
                            d['sp_ethyleno']=None
                            d['stateProcess']=None
                            d['inyeccion_pwm']=None
                            d['longitud']=None
                            d['latitud']=None
                            d['ethylene']=None
                            print("sssssssss")
                            print(d['fecha'])
                            x1=d.copy()
                            x1['created_at']=x1['created_at'].isoformat()
                            x1['fecha']=x1['fecha'].isoformat()
                            print(d['fecha'])
                            response = requests.post(urll, headers=headers, json=x1)
                            print(response.status_code)
                            print(response.text)

                        resultado.append(d)
                        d1 = {
                            "set_point":d["set_point"],
                            "return_air":d["return_air"],
                            "temp_supply_1":d["temp_supply_1"],
                            "evaporation_coil":d["evaporation_coil"],
                            "fecha":d["fecha"]
                        }
                        ultimo_guardado = d1
                        print(ultimo_guardado)

    return [resultado,ultimo_guardado]


def enviar_datos(d, url, headers):
    """Envía los datos del dispositivo a la URL especificada."""
    x1 = d.copy()
    x1['created_at'] = x1['created_at'].isoformat()
    x1['fecha'] = x1['fecha'].isoformat()
    response = requests.post(url, headers=headers, json=x1)
    print(f"Enviado {x1['imei']}: {response.status_code} - {response.text}")
    return response


async def controlar_etileno_miami_ics(): #procesar_etileno
    mensaje ="NA"
    #consultar el ultimo registro enviado
    miami_ics = ["863576047563643", "868428045359407"]
    control_collection = collection(bd_gene("control"))
    for imei in miami_ics:
        notificacions = []
        async for notificacion in control_collection.find({"imei":imei},{"_id":0}).sort({"fecha_creacion":-1}).limit(1):
            notificacions.append(notificacion)
        ultimo_dato=notificacions

        #ultimo_dato = await control_collection.find(filtro).sort(orden).limit(1)
        if ultimo_dato:
            ultimo_registro = ultimo_dato[0]
            #comparar ultimo dato con la fecha actual , si  han pasado menos de 5 mintos salir de funcion 
            tiempo_actual = datetime.utcnow()
            tiempo_ultimo_registro = ultimo_registro["fecha_creacion"]
            diferencia_tiempo = (tiempo_actual - tiempo_ultimo_registro).total_seconds() / 60
            if diferencia_tiempo < 5:
                print(f"Último registro para {imei} fue hace {diferencia_tiempo} minutos. Saliendo de la función.")
                return False

    #recorrer los imei
    capturar_fecha_miami = []
    toda_info = []

    for imei in miami_ics:
        print(f"Procesando IMEI: {imei}")
        #consultar el ultimo registro enviado
        print("base de datos oficial")
        print(bd_oficial(imei))
        colleccion_oficial = collection(bd_oficial(imei))
        ultimo_registro = None
        #filtro = {"imei": imei}
        #orden = [("fecha", -1)]
        #ultimo_dato = await colleccion_oficial.find(filtro).sort(orden).limit(1)

        notificacions_ok = []
        async for notificacion in colleccion_oficial.find({"imei":imei},{"_id":0,"ethylene":1,"sp_ethyleno":1,"stateProcess":1,"inyeccion_hora":1,"consumption_ph_1":1,
        "imei":1,"fecha":1}).sort({"fecha":-1}).limit(1):
            notificacions_ok.append(notificacion)
        ultimo_dato=notificacions_ok

        if ultimo_dato:
            ultimo_registro = ultimo_dato[0]
            #guardar la fecha del ultimo registro en capturar_fecha_miami
            capturar_fecha_miami.append(ultimo_registro["fecha"])
            toda_info.append(ultimo_registro)
            print(f"Último registro encontrado para {imei}: {ultimo_registro['fecha']}")
        else:
            #sino se encuentrar agregar nulo a capturar_fecha_miami
            capturar_fecha_miami.append(None)
            toda_info.append("0")
            print(f"No se encontró registro previo para {imei}")
    #comparar cual es la fecha mas reciente y su posiicon en el array 
    if all(fecha is None for fecha in capturar_fecha_miami):
        fecha_mas_reciente = None
        posicion = -1
    else:
        fecha_mas_reciente = max(fecha for fecha in capturar_fecha_miami if fecha is not None)
        posicion = capturar_fecha_miami.index(fecha_mas_reciente)
    imei_seleccionado = miami_ics[posicion] if posicion != -1 else miami_ics[0]
    print(f"IMEI seleccionado para procesamiento: {imei_seleccionado}")
    #infomacion seleccionada 
    print(f"Posición de la fecha más reciente: {posicion}")
    print(toda_info)
    print(posicion)
    info_seleccionada = toda_info[posicion] if posicion != -1 else None
    if info_seleccionada :
        #leer etileno y sp_ethyleno
        etileno = info_seleccionada.get("ethylene", None)
        sp_ethyleno = info_seleccionada.get("sp_ethyleno", None)
        stateProcess = info_seleccionada.get("stateProcess", None)
        inyeccion_hora = info_seleccionada.get("inyeccion_hora", None)
        #actualizar todos los registros de la coleccion oficial con los datos leidos
        corriente = info_seleccionada.get("consumption_ph_1", None)
        print(f"Datos para {imei_seleccionado} - Etileno: {etileno}, SP Etileno: {sp_ethyleno}, StateProcess: {stateProcess}, Inyeccion Hora: {inyeccion_hora}, Corriente: {corriente}")

        if corriente is not None and etileno is not None and sp_ethyleno is not None and stateProcess is not None and inyeccion_hora is not None:
            print(corriente)
            print(stateProcess)
            #if corriente > 0 and stateProcess ==5 and inyeccion_hora >0:
            if  inyeccion_hora >0:
                falta = sp_ethyleno - etileno
                print(f"Falta para SP 125: {falta}")
                if falta > 0:
                    factor=2.1
                    tiempo =falta/factor
                    #redondear a entero si es 0.1 a 1 , si es 2.6 a 3
                    tiempo = int(tiempo) if tiempo % 1 < 0.5 else int(tiempo) + 1
                    if tiempo > 0: 
                        #enviar comando de control de etileno pa que aumente etileno

                        comando = "1X04,UNIT111,RELE(1,"+str(tiempo)+")R,12341X02"
                        objeto_comando ={
                            "imei": imei_seleccionado,
                            "comando": comando,
                            "fecha_creacion": datetime.utcnow(),
                            "fecha_ejecucion": None,
                            "dispositivo": "MIAMI ICS",
                            "evento":"Control automatico",
                            "user":"demonio",
                            "receta":"demonio",
                            "estado":1,
                            "tipo":0,
                            "id":0,
                            "status":1,
                            "dato":None
                            
                            }
                            # insertar comando en la coleccion de control
                        collection(bd_gene("control")).insert_one(objeto_comando)
                        print("tiempo de inyeccion",tiempo)
                        print(f"Comando enviado para aumentar etileno en {imei_seleccionado}: {comando}")
                        mensaje = f"Comando enviado para aumentar etileno en {imei_seleccionado}: {comando}"
                    else:
                        print(f"No se necesita aumentar etileno del {imei_seleccionado}")
                        mensaje = f"No se necesita aumentar etileno del {imei_seleccionado}"
                else :
                    # sacar un promedio del campo "ethylene" del array "toda_info" , excluir los valores nulos
                    etileno_valores = [info.get("ethylene") for info in toda_info if info != "0" and info.get("ethylene") is not None]
                    print(etileno_valores)
                    # necesito el menor valor de etileno_valores
                    if etileno_valores:
                        etileno_menor = min(etileno_valores)
                        print(f"El menor valor de etileno es: {etileno_menor}")
                        sp_ethyleno=125
                        falta_2 = sp_ethyleno - etileno_menor
                        print(f"Falta para SP 125: {falta}")
                        factor=2.1
                        tiempo =falta_2/factor
                        #redondear a entero si es 0.1 a 1 , si es 2.6 a 3
                        tiempo = int(tiempo) if tiempo % 1 < 0.5 else int(tiempo) + 1
                        if tiempo > 0: 
                            #enviar comando de control de etileno pa que aumente etileno

                            comando = "1X04,UNIT111,RELE(1,"+str(tiempo)+")R,12341X02"
                            objeto_comando ={
                                "imei": imei_seleccionado,
                                "comando": comando,
                                "fecha_creacion": datetime.utcnow(),
                                "fecha_ejecucion": None,
                                "dispositivo": "MIAMI ICS",
                                "evento":"Control automatico",
                                "user":"demonio",
                                "receta":"demonio",
                                "estado":1,
                                "tipo":0,
                                "id":0,
                                "status":1,
                                "dato":None
                                
                                }
                                # insertar comando en la coleccion de control
                            collection(bd_gene("control")).insert_one(objeto_comando)
                            print("tiempo de inyeccion",tiempo)
                            print(f"Comando enviado para aumentar etileno en {imei_seleccionado}: {comando}")
                            mensaje = f"Comando enviado para aumentar etileno en {imei_seleccionado}: {comando}"
                        else:
                            print(f"No se necesita aumentar etileno del {imei_seleccionado}")
                            mensaje = f"No se necesita aumentar etileno del {imei_seleccionado}"


    return mensaje



def decision_datos(datos, rango_dias, ultimo_guardado=None):
    # Definir el intervalo y tolerancia según el rango de días
    if rango_dias <= 6:
        intervalo = 5  # minutos
        tolerancia = 0.05  # 5%
    elif 6 < rango_dias <= 24:
        intervalo = 20  # minutos
        tolerancia = 0.15  # 15%
    else:
        intervalo = 60  # minutosACCIONES /FUNCIONES 
        tolerancia = 0.30  # 30%

    resultado = []
    urll = "http://161.132.206.104:9112/Madurador/TestIntegracion/"
    url2 = "http://161.132.206.104:9010/contenedores/actualizar_data"
    headers = {'Content-Type': 'application/json'}
    headers_3 = {'Content-Type': 'application/json'}

    imei_to_telemetria = {
        #"867858039011138": 15056,
        "868428046606400": 15681, #DEXTERITY
        "867372054388405": 15689,
        "866782045355159": 15690,
        "863576047563643" :15696, #MIAMI ICS
        "868428045359407" :15695, #MIAMI ICS
        "867858038958891" :15580,
        "868428048461143" :15713,
        "868428045956228" :15716,
        "867372053908104" :15720,
        "860389053949943" :15718, #cerro prieto 
        "860389058881869" :15702,#atmosfera controlada termoking #YA NO ESTA
        "863576047493072" :15722,
        "863576040872710" :15692,
        "866782048555920" :15723,
        "867858038181122" :15724,
        "867273026135645" :15725,
        "866782043479886" :15726,
        "863576040087178" :15727,
        "863576044440670" :15728,
        "860389056032945" :15729,
        "860389050117791" :15730,
        "865674031132489" :15575, # YA NO HAY 
        "863576049946101" :15731,
        "865674032703536" :15732,
        "860389053784506" :15244,
        "860389051345177" :15733,# YA NO HAY 
        "860389052204704" :15734,
        "868428042700835" :15735,
        "860389052811730" :15736,
        "860389054097734" :15737,
        "860389054097734" :4638, #huevos incubables
        "864764030426726" :15738,
        "868428040780441" :15739,
        "866262037035077" :15740,
        "866262033912279" :15741,
        "UNIT444,ZGRU9999992" : 15757,
        "UNIT333,ZGRU9999993": 15756,
        "UNIT222,ZGRU9999994":15755,
        "UNIT111,ZGRU9999995" :15754,
        "UNIT555,ZGRU9999991" :15753,

        "866782049849769": 15233, #vueltaok
        "866029038957066":15779,
        "867858038890581":15780,
        "868428047855956":15781,
        # nueva integracion 
        "868428044554560":15787,
        "860719026077952":15788,
        "862643039498120":15789, 
        #tercera seccion
        "868428048593994":15792,
        "865992036630343":15793,
        "863576042561097":15794,
        "860389051987200":15790,
        #cuarta seccion
        "867858038371947":15865,
        "867856038041221":15866,
        "863576044750060":15867,
        "860389052419336":15868,
        "863576045638595":15869,

        #Quinta Seccion
        "163576045638595":15915,
        "867858039011138":15914,
        "862643038233353":15913,
        "866262032004219":15912,
        "867856035103578":15911,
        "860389052139660":15703,
        #base sacramento 
        "SACRAMENTO1": 15953,
        "SACRAMENTO2": 15954,
        #base grrenbox
        "CC:DB:A7:9D:F3:E8":15955,
        "0C:B8:15:F2:C7:A0":15956,
        "28:05:A5:2B:E9:88":15957,
        "28:05:A5:2A:FA:04":15958,
        "28:05:A5:2C:A9:E4":15959,
        "866029036441303": 15986,
        "863576043703052":15993,
        "868428041343744":15994,
        

    
        #actualizacion 05/02/2026
        "863576046322843":15964,      
        "860389053575888": 15691 #NO HAY
        
    }

    # Recorrer los datos
    for d in datos:
        d = estructura_termoking(d)

        # Verificar si el imei está en el diccionario y enviar los datos
        if d['imei'] in imei_to_telemetria:
            #data.setdefault("ethylene", None) 
            #data.setdefault("inyeccion_hora", None) 
            #data.setdefault("sp_ethyleno", None) 
            #data.setdefault("stateProcess", None)  
            # Asignar valores iniciales
            print("jojojojo")
            print(d)
            print("jojojojo")
            d['created_at'] = d['fecha']
            d['telemetria_id'] = imei_to_telemetria[d['imei']]
            if "sp_ethyleno" in d and d["sp_ethyleno"] is not None:
                d["sp_ethyleno"]=d["sp_ethyleno"]
            else:
                d["sp_ethyleno"]=None
            if "stateProcess" in d and d["stateProcess"] is not None:
                d["stateProcess"]=d["stateProcess"]
            else:
                d["stateProcess"]=None
            if "inyeccion_hora" in d and d["inyeccion_hora"] is not None:
                d["inyeccion_hora"]=d["inyeccion_hora"]
            else:
                d["inyeccion_hora"]=None
            if "ethylene" in d and d["ethylene"] is not None:
                d["ethylene"]=d["ethylene"]
            else:
                d["ethylene"]=None

            #d["sp_ethyleno"] = d.get("sp_ethyleno") if d.get("sp_ethyleno") is not None else None
            #d["stateProcess"] = d.get("stateProcess") if d.get("stateProcess") is not None else None
            #d["inyeccion_hora"] = d.get("inyeccion_hora") if d.get("inyeccion_hora") is not None else None
            #d["ethylene"] = d.get("ethylene") if d.get("ethylene") is not None else None

            d['inyeccion_pwm'] = None
            d['longitud'] = None
            d['latitud'] = None


            # Generar el JSON a enviar
            json_ok_ok = {
                "ultima_fecha": d['created_at'].strftime("%Y-%m-%d %H:%M:%S"),
                "fecha": d['created_at'].strftime("%Y-%m-%d %H:%M:%S"),
                "set_point": d['set_point'],
                "return_air": d['return_air'],
                "temp_supply_1": d['temp_supply_1'],
                "ambient_air": d['ambient_air'],
                "relative_humidity": d['relative_humidity'],
                "avl": d['avl'],
                "inyeccion_pwm": d['inyeccion_pwm'],
                "inyeccion_hora": d['inyeccion_hora'],
                "ethylene": d['ethylene'],
                "set_point_co2": d['set_point_co2'],
                "co2_reading": d['co2_reading'],
                "humidity_set_point": d['humidity_set_point'],
                "sp_ethyleno": d['sp_ethyleno'],
                "compress_coil_1": d['compress_coil_1'],
                "power_state": d['power_state'],
                "evaporation_coil": d['evaporation_coil'],
                "controlling_mode": d['controlling_mode'],
                "stateProcess": d['stateProcess'],
                "cargo_1_temp": d['cargo_1_temp'],
                "cargo_2_temp": d['cargo_2_temp'],
                "cargo_3_temp": d['cargo_3_temp'],
                "cargo_4_temp": d['cargo_4_temp'],
                "o2_reading": d['o2_reading'],
                "set_point_o2": d['set_point_o2'],

                "condensation_coil": d['condensation_coil'],
                "consumption_ph_1": d['consumption_ph_1'],
                "consumption_ph_2": d['consumption_ph_2'],
                "consumption_ph_3": d['consumption_ph_3'],
                "evaporator_speed": d['evaporator_speed'],
                "capacity_load": d['capacity_load'],
                "humidity_control": d['humidity_control'],
                "condenser_speed": d['condenser_speed'],
                "line_frequency": d['line_frequency'],
                "line_voltage": d['line_voltage'],

                "fresh_air_ex_mode": d['fresh_air_ex_mode'],
                "telemetria_id": d['telemetria_id']
            }

            if d['telemetria_id'] ==157130 :
                json_ok_ok['set_point'] =-0.5
                #generar_numero(0, -20, 15)
                json_ok_ok['return_air'] =generar_numero(0.4, -20, 20)
                json_ok_ok['temp_supply_1'] =generar_numero(-0.5, -30, 20)
                json_ok_ok['ambient_air'] =generar_numero(25, -100, 200)
                json_ok_ok['relative_humidity'] =generar_numero(87, -100, 200)
                json_ok_ok['power_state'] =1
                json_ok_ok['cargo_1_temp'] =generar_numero(0, -16, 16)
                json_ok_ok['cargo_2_temp'] =generar_numero(0, -16, 16)
                json_ok_ok['cargo_3_temp'] =generar_numero(0.2, -16, 16)

                d['set_point']=json_ok_ok['set_point'] 
                d['return_air']=json_ok_ok['return_air'] 
                d['temp_supply_1']=json_ok_ok['temp_supply_1'] 
                d['ambient_air']=json_ok_ok['ambient_air']
                d['relative_humidity']=json_ok_ok['relative_humidity']
                d['power_state']=json_ok_ok['power_state'] 
                d['cargo_1_temp']=json_ok_ok['cargo_1_temp']
                d['cargo_2_temp']=json_ok_ok['cargo_2_temp']
                d['cargo_3_temp']=json_ok_ok['cargo_3_temp'] 
            


                    








            # Enviar los datos a la URL2
            response1 = requests.post(url2, headers=headers_3, json=json_ok_ok)
            print(response1.status_code)
            print(response1.text)

            # Si hay que enviar también a otro URL, lo hacemos aquí
            response2 = enviar_datos(d, urll, headers)
            print(response2.status_code)

        # El último guardado se actualiza de acuerdo a los valores
        if ultimo_guardado is None:
            if d['set_point'] is None and d['return_air'] is None:
                ultimo_guardado = None
            else:
                ultimo_guardado = {
                    "set_point": d['set_point'],
                    "return_air": d['return_air'],
                    "temp_supply_1": d['temp_supply_1'],
                    "evaporation_coil": d['evaporation_coil'],
                    "fecha": d["fecha"]
                }

                if d['imei'] in imei_to_telemetria:
                    x1 = d.copy()
                    print("jejejejejeje")
                    print(x1)
                    print("jejejejejeje")

                    x1['created_at'] = x1['created_at'].isoformat()
                    x1['fecha'] = x1['fecha'].isoformat()
                    response = requests.post(urll, headers=headers, json=x1)
                    print(response.status_code)
                    print(response.text)

                resultado.append(d)

    return [resultado, ultimo_guardado]



def generar_numero_2(base,inicio,final):
    # Genera un número entero aleatorio entre -20 y 15
    aleatorio = random.randint(inicio, final)
    # Calcula el nuevo valor
    resultado = base + (aleatorio / 100)
    # Redondea a un decimal
    resultado_redondeado = round(resultado, 1)
    return aleatorio, resultado_redondeado

async def procesar_data_termoking():
    #validamos los procesos realizados el mes actual 
    data_proceso_actual = collection(bd_gene("proceso"))
    xl = bd_oficial()
    print(xl)
    colleccion_oficial = collection(bd_oficial())

    datos_5 = None
    datos_20 = None
    datos_60 = None
    hasta =None
    async for notificacion in data_proceso_actual.find({"estado":1},{"_id":0}).sort({"fecha_inicio":-1}):
        #consultar a coleccion oficial si existe el imei en cuestion 
        data_oficial = await colleccion_oficial.find_one({"imei":notificacion['imei'] ,"estado":1},{"_id":0})
        mensaje = "imei oficial " if data_oficial else "no hay imei en oficial"
        print(">>>>>>>>>>>>>>>>>>>>>>>>")
        print(data_oficial)
        print(">>>>>>>>>>>>>>>>>>>>>>>>")
        if data_oficial :
            datos_5 =data_oficial.get('datos_5', None)
            datos_20 =data_oficial.get('datos_20', None)
            datos_60 =data_oficial.get('datos_60', None)
            hasta =data_oficial.get('hasta', None)
        consulta_oficial = { "fecha": {"$gt": data_oficial["hasta"]}} if hasta else {}
        data_procesar = []
        base_procesar =str(notificacion['imei'])+"OK"
        procesar_collection = collection(bd_gene(base_procesar))
        cont =0
        valor_hasta =hasta
        #guardardamos en base de datos cada 5 minutos
        bd_5_minutos= collection(bd_oficial(notificacion['imei']))
        async for notificacion_ok in procesar_collection.find(consulta_oficial,{"_id":0}).sort({"fecha":1}).limit(50):
            data_procesar.append(notificacion_ok)
            hasta =notificacion_ok['fecha']
            cont+=1
        #validamos la solicitud de informacion :
        print("++++ cantidad de datos agregados")
        print(cont)
        print("*****")
        print(notificacion['imei'])
        validar_60 = decision_datos(data_procesar,3,datos_60)

        if validar_60[0] :
            many_5 = await bd_5_minutos.insert_many(validar_60[0])
            # TELEMTRIA ID 15575

        if data_oficial :
            #si hay datos se entiende que se actualiza 
            estructura_data_oficial = {
                "ultimo_proceso" : datetime.now(),
                "data_5": validar_60[1],
                "hasta":hasta
            }
            oficial_ok = await colleccion_oficial.update_one({"imei":notificacion['imei']},{"$set":estructura_data_oficial})

        else :
            #sino existe se crea de cero
            estructura_data_oficial = {
                "imei": notificacion['imei'],
                "proceso_inicio" : datetime.now(),
                "data_5": validar_60[1],
                "estado":1,
                "hasta":hasta
            }
            oficial_ok = await colleccion_oficial.insert_one(estructura_data_oficial)
        hasta =None    
    return 0


# Campos elementales para el endpoint de último estado (tabla)
COLECCION_FLEET_LATEST_TERMOKING = "fleet_latest_termoking"

# compact = subset liviano; full = documento oficial completo (estructura_termoking + meta)
_CAMPOS_ULTIMO_ESTADO = [
    "temp_supply_1", "temp_supply_2", "return_air", "evaporation_coil", "condensation_coil",
    "compress_coil_1", "ambient_air", "relative_humidity", "co2_reading", "o2_reading",
    "cargo_1_temp", "cargo_2_temp", "cargo_3_temp", "cargo_4_temp",
    "line_voltage", "line_frequency", "battery_voltage", "power_kwh",
    "consumption_ph_1", "consumption_ph_2", "consumption_ph_3",
    "numero_alarma", "alarm_present", "sp_ethyleno", "ethylene", "set_point_o2", "set_point_co2",
    "power_state", "capacity_load", "humidity_control", "humidity_set_point",
    "fresh_air_ex_mode", "fresh_air_ex_rate", "condenser_speed",
    "telemetria_id", "created_at", "fecha", "longitud", "latitud", "set_point",
]

# Campos que debe traer view=full (paridad con histórico/detalle)
CAMPOS_DETALLE_ESPERADOS = [
    "temp_supply_1", "temp_supply_2", "return_air", "evaporation_coil", "condensation_coil",
    "compress_coil_1", "compress_coil_2", "ambient_air", "cargo_1_temp", "cargo_2_temp",
    "cargo_3_temp", "cargo_4_temp", "relative_humidity", "avl", "suction_pressure",
    "discharge_pressure", "line_voltage", "line_frequency", "consumption_ph_1",
    "consumption_ph_2", "consumption_ph_3", "co2_reading", "o2_reading", "evaporator_speed",
    "condenser_speed", "battery_voltage", "power_kwh", "power_trip_reading",
    "power_trip_duration", "suction_temp", "discharge_temp", "supply_air_temp",
    "return_air_temp", "dl_battery_temp", "dl_battery_charge", "power_consumption",
    "power_consumption_avg", "suction_pressure_2", "suction_temp_2", "alarm_present",
    "set_point", "capacity_load", "power_state", "controlling_mode", "humidity_control",
    "humidity_set_point", "fresh_air_ex_mode", "fresh_air_ex_rate", "fresh_air_ex_delay",
    "set_point_o2", "set_point_co2", "defrost_term_temp", "defrost_interval",
    "water_cooled_conde", "usda_trip", "evaporator_exp_valve", "suction_mod_valve",
    "hot_gas_valve", "economizer_valve", "sp_ethyleno", "stateProcess", "inyeccion_hora",
    "ethylene", "numero_alarma", "alarma_01", "alarma_02", "alarma_03", "alarma_04",
    "alarma_05", "alarma_06", "alarma_07", "alarma_08", "alarma_09", "alarma_10",
    "imei", "fecha",
]


def _snapshot_tiene_campos_completos(doc: Optional[Dict[str, Any]]) -> bool:
    if not isinstance(doc, dict) or not doc:
        return False
    keys = set(doc.keys())
    rich = {
        "ambient_air", "relative_humidity", "battery_voltage", "line_voltage",
        "line_frequency", "humidity_control", "consumption_ph_1", "ethylene",
    }
    return len(keys) >= 30 or len(keys & rich) >= 4


def _serializar_documento_oficial(doc: Dict[str, Any]) -> Dict[str, Any]:
    from apiok.serialize import json_safe

    out = json_safe(doc)
    return out if isinstance(out, dict) else {}


def _filtrar_campos_elementales(doc: Dict[str, Any], *, full: bool = False) -> Dict[str, Any]:
    """Deja solo los campos elementales; fechas a ISO string."""
    if full:
        return _serializar_documento_oficial(doc)

    out = {}
    for k in _CAMPOS_ULTIMO_ESTADO:
        v = doc.get(k)
        if isinstance(v, datetime):
            v = v.isoformat()
        out[k] = v
    return out


def _fecha_ultima_como_gmt5(fecha_ultima: Optional[datetime]) -> Optional[datetime]:
    """Interpreta la fecha almacenada (naive) como GMT-5 para comparar con ahora en GMT-5."""
    if fecha_ultima is None:
        return None
    if fecha_ultima.tzinfo is not None:
        return fecha_ultima
    return fecha_ultima.replace(tzinfo=GMT5)


def _calcular_estado_conexion(fecha_ultima: Optional[datetime]) -> str:
    """online <= 30 min, wait 30 min - 24 h, offline > 24 h. Fechas en GMT-5."""
    fecha_gmt5 = _fecha_ultima_como_gmt5(fecha_ultima)
    if fecha_gmt5 is None:
        return "offline"
    ahora = _ahora_gmt5()
    delta = ahora - fecha_gmt5
    minutos = delta.total_seconds() / 60
    if minutos <= 30:
        return "online"
    if minutos <= 24 * 60:
        return "wait"
    return "offline"


def _cerca_set_point(val: Any, set_point_val: Any, margen: float = 5.0) -> bool:
    """True si val está dentro de ±margen respecto a set_point."""
    try:
        v = float(val)
        sp = float(set_point_val)
        return abs(v - sp) <= margen
    except (TypeError, ValueError):
        return False


def _calcular_en_defrost(
    set_point_val: Any,
    temp_supply_1_val: Any,
    return_air_val: Any,
    evaporation_coil_val: Any,
) -> Optional[bool]:
    """
    Defrost: uno de temp_supply_1 o return_air cerca de set_point,
    y evaporation_coil (resistencia de deshielo) elevada en rango ~12 a 30 °C.
    """
    try:
        evap = float(evaporation_coil_val)
    except (TypeError, ValueError):
        return None
    if evap < 12 or evap > 30:
        return False
    sp = set_point_val
    cerca = _cerca_set_point(temp_supply_1_val, sp) or _cerca_set_point(return_air_val, sp)
    return cerca


def _calcular_en_rango(set_point_val: Any, return_air_val: Any) -> Optional[bool]:
    """True si return_air está en rango ±5 respecto a set_point; None si no aplica."""
    try:
        sp = float(set_point_val)
        ra = float(return_air_val)
    except (TypeError, ValueError):
        return None
    return abs(ra - sp) <= 5



def _armar_item_dispositivo_lista(imei: str, ultimo: Optional[dict], *, full: bool = True) -> Dict[str, Any]:
    fecha_ultima: Optional[datetime] = None
    if ultimo:
        fecha_ultima = ultimo.get("fecha") or ultimo.get("created_at")
        if isinstance(fecha_ultima, str):
            try:
                fecha_ultima = datetime.fromisoformat(fecha_ultima.replace("Z", "+00:00")).replace(tzinfo=None)
            except ValueError:
                fecha_ultima = None
    fecha_gmt5 = _fecha_ultima_como_gmt5(fecha_ultima)
    estado_conexion = _calcular_estado_conexion(fecha_ultima)
    ahora_gmt5 = _ahora_gmt5()
    if fecha_gmt5 is not None:
        minutos_desde = round((ahora_gmt5 - fecha_gmt5).total_seconds() / 60, 1)
        ultima_actualizacion = fecha_ultima.isoformat() if fecha_ultima else None
    else:
        minutos_desde = None
        ultima_actualizacion = None

    if ultimo:
        dato = _filtrar_campos_elementales(ultimo, full=full)
        if dato.get("created_at") is None and fecha_ultima:
            dato["created_at"] = fecha_ultima.isoformat()
        elif isinstance(dato.get("created_at"), datetime):
            dato["created_at"] = dato["created_at"].isoformat()
        power_state = ultimo.get("power_state")
        power_state_texto = "on" if power_state == 1 else "off"
        en_rango = _calcular_en_rango(ultimo.get("set_point"), ultimo.get("return_air"))
        en_defrost = _calcular_en_defrost(
            ultimo.get("set_point"),
            ultimo.get("temp_supply_1"),
            ultimo.get("return_air"),
            ultimo.get("evaporation_coil"),
        )
    else:
        dato = {} if full else {k: None for k in _CAMPOS_ULTIMO_ESTADO}
        power_state_texto = None
        en_rango = None
        en_defrost = None

    return {
        "imei": imei,
        "estado_conexion": estado_conexion,
        "ultima_actualizacion": ultima_actualizacion,
        "minutos_desde_ultimo_dato": minutos_desde,
        "power_state_texto": power_state_texto,
        "en_rango": en_rango,
        "en_defrost": en_defrost,
        "ultimo_dato": dato,
    }


def _construir_doc_fleet_latest(imei: str, ultimo: Optional[dict]) -> dict:
    item = _armar_item_dispositivo_lista(imei, ultimo, full=True)
    item["estado"] = 1
    item["actualizado"] = _ahora_naive_gmt5().isoformat()
    return item


async def _upsert_fleet_latest_termoking(imei: str, ultimo: Optional[dict]) -> None:
    if not imei or not ultimo:
        return
    col_latest = collection(COLECCION_FLEET_LATEST_TERMOKING)
    await col_latest.update_one(
        {"imei": imei},
        {"$set": _construir_doc_fleet_latest(imei, ultimo)},
        upsert=True,
    )


def _recalcular_conexion(fecha_ultima: Any) -> Tuple[str, Optional[float]]:
    """La foto guarda el estado de cuando llegó la trama. Al servir se mide otra vez."""
    fecha = None
    if isinstance(fecha_ultima, datetime):
        fecha = fecha_ultima
    elif isinstance(fecha_ultima, str) and fecha_ultima.strip():
        try:
            fecha = datetime.fromisoformat(fecha_ultima.replace("Z", "+00:00"))
        except ValueError:
            fecha = None
    if fecha is None:
        return "offline", None
    gmt5 = _fecha_ultima_como_gmt5(fecha if fecha.tzinfo else fecha.replace(tzinfo=None))
    if gmt5 is None:
        return "offline", None
    minutos = round((_ahora_gmt5() - gmt5).total_seconds() / 60, 1)
    if minutos < 0:
        minutos = 0.0
    return _calcular_estado_conexion(fecha), minutos


def _adaptar_doc_fleet_latest_a_respuesta(doc: Dict[str, Any], *, full: bool) -> Dict[str, Any]:
    crudo = doc.get("ultimo_dato") or {}
    fecha = doc.get("ultima_actualizacion")
    if not fecha and isinstance(crudo, dict):
        fecha = crudo.get("created_at") or crudo.get("fecha")
    estado, minutos = _recalcular_conexion(fecha)
    ultimo = crudo
    if isinstance(ultimo, dict):
        ultimo = _filtrar_campos_elementales(ultimo, full=full)
    return {
        "imei": doc.get("imei"),
        "estado_conexion": estado,
        "ultima_actualizacion": doc.get("ultima_actualizacion"),
        "minutos_desde_ultimo_dato": minutos,
        "power_state_texto": doc.get("power_state_texto"),
        "en_rango": doc.get("en_rango"),
        "en_defrost": doc.get("en_defrost"),
        "ultimo_dato": ultimo if isinstance(ultimo, dict) else {},
    }


async def ultimo_estado_dispositivos_termoking(view: str = "compact") -> Dict[str, Any]:
    """
    Último estado de cada dispositivo.
    Prioriza snapshot dedicado fleet_latest_termoking; fallback a proceso+oficial.
    """
    full = str(view).lower() == "full"
    dispositivos: List[Dict[str, Any]] = []
    col_latest = collection(COLECCION_FLEET_LATEST_TERMOKING)

    latest_rows: List[dict] = []
    async for row in col_latest.find({"estado": 1}, {"_id": 0}).sort("imei", 1):
        latest_rows.append(row)

    usable = [
        r for r in latest_rows
        if _snapshot_tiene_campos_completos(r.get("ultimo_dato") or {})
    ]
    if usable and (not full or len(usable) >= max(1, int(len(latest_rows) * 0.5))):
        for row in latest_rows:
            ud = row.get("ultimo_dato") or {}
            if full and not _snapshot_tiene_campos_completos(ud):
                imei = row.get("imei")
                if not imei:
                    continue
                coll_oficial = collection(bd_oficial(imei))
                ultimo = await coll_oficial.find_one({}, {"_id": 0}, sort=[("_id", -1)])
                item = _armar_item_dispositivo_lista(imei, ultimo, full=full)
                if _snapshot_tiene_campos_completos(item.get("ultimo_dato") or {}):
                    await collection(COLECCION_FLEET_LATEST_TERMOKING).update_one(
                        {"imei": imei},
                        {"$set": {**item, "estado": 1, "actualizado": _ahora_naive_gmt5().isoformat()}},
                        upsert=True,
                    )
                dispositivos.append(item)
            else:
                dispositivos.append(_adaptar_doc_fleet_latest_a_respuesta(row, full=full))
    else:
        data_proceso_actual = collection(bd_gene("proceso"))
        async for notificacion in data_proceso_actual.find({"estado": 1}, {"_id": 0, "imei": 1, "hasta": 1}):
            imei = notificacion.get("imei")
            if not imei:
                continue
            coll_oficial = collection(bd_oficial(imei))
            ultimo = await coll_oficial.find_one({}, {"_id": 0}, sort=[("_id", -1)])
            item = _armar_item_dispositivo_lista(imei, ultimo, full=full)
            # Materializa snapshot aunque el oficial aún esté vacío (equipo offline / sin decode).
            await collection(COLECCION_FLEET_LATEST_TERMOKING).update_one(
                {"imei": imei},
                {"$set": {**item, "estado": 1, "actualizado": _ahora_naive_gmt5().isoformat()}},
                upsert=True,
            )
            dispositivos.append(item)

    online = sum(1 for d in dispositivos if d["estado_conexion"] == "online")
    wait = sum(1 for d in dispositivos if d["estado_conexion"] == "wait")
    offline = sum(1 for d in dispositivos if d["estado_conexion"] == "offline")
    en_defrost_count = sum(1 for d in dispositivos if d.get("en_defrost") is True)
    power_on_count = sum(1 for d in dispositivos if d.get("power_state_texto") == "on")
    power_off_count = sum(1 for d in dispositivos if d.get("power_state_texto") == "off")

    return {
        "resumen": {
            "total_dispositivos": len(dispositivos),
            "online": online,
            "wait": wait,
            "offline": offline,
            "en_defrost": en_defrost_count,
            "power_on": power_on_count,
            "power_off": power_off_count,
            "zona_horaria": "GMT-5",
        },
        "dispositivos": dispositivos,
    }


async def grafica_total(ztrack_data: dict) -> dict:
    conforme =str(ztrack_data['imei'])+"OK"
    conforme_collection = collection(bd_gene(conforme))
    imei =ztrack_data['imei']
    notificacion_procesos=[]
    set_point=[]
    temp_supply_1=[]
    return_air=[]
    evaporation_coil=[]
    ambient_air=[]
    capacity_load=[]
    cargo_1_temp=[]
    cargo_2_temp=[]
    cargo_3_temp=[]
    cargo_4_temp=[]
    relative_humidity=[]
    co2_reading=[]
    power_state=[]
    fecha =[]
    async for notificacion_proceso in conforme_collection.find({"imei":ztrack_data['imei'] },{"_id":0,"set_point":1,
        "temp_supply_1":1,"return_air":1,"evaporation_coil":1,"ambient_air":1,"capacity_load":1,"cargo_1_temp":1,"cargo_2_temp":1,"cargo_3_temp":1,
        "cargo_4_temp":1,"relative_humidity":1,"co2_reading":1,"power_state":1,"fecha":1}).sort({"fecha":-1}).limit(200):
        if notificacion_proceso.get('set_point', 0) and notificacion_proceso.get('temp_supply_1', 0) :
            set_point.append(procesar_temp(notificacion_proceso['set_point']))
            temp_supply_1.append(procesar_temp(notificacion_proceso['temp_supply_1']))
            return_air.append(procesar_temp(notificacion_proceso['return_air']))
            evaporation_coil.append(procesar_temp(notificacion_proceso['evaporation_coil']))
            ambient_air.append(procesar_temp(notificacion_proceso['ambient_air']))
            capacity_load.append(procesar_por(notificacion_proceso['capacity_load']))
            cargo_1_temp.append(procesar_temp(notificacion_proceso['cargo_1_temp']))
            cargo_2_temp.append(procesar_temp(notificacion_proceso['cargo_2_temp']))
            cargo_3_temp.append(procesar_temp(notificacion_proceso['cargo_3_temp']))
            cargo_4_temp.append(procesar_temp(notificacion_proceso['cargo_4_temp']))
            relative_humidity.append(procesar_por(notificacion_proceso['relative_humidity']))
            co2_reading.append(procesar_co2(notificacion_proceso['co2_reading']))
            power_state.append(notificacion_proceso['power_state'])
            fecha.append(notificacion_proceso['fecha'])
    notificacion_procesos={
        "set_point":set_point ,
        "temp_supply_1": temp_supply_1,
        "return_air": return_air,
        "evaporation_coil":evaporation_coil ,
        "ambient_air": ambient_air,
        "capacity_load":capacity_load ,
        "cargo_1_temp": cargo_1_temp,
        "cargo_2_temp": cargo_2_temp,
        "cargo_3_temp": cargo_3_temp,
        "cargo_4_temp": cargo_4_temp,
        "relative_humidity": relative_humidity,
        "co2_reading": co2_reading,
        "power_state": power_state,
        "fecha":fecha 

    }
    return notificacion_procesos

#ver comandos inscritos por imei

#homolgar a ZTRACK GENERAL para que se vea en ztrack.app


async def procesar_data_madurador_miami_2():
    # generar procesos no comtemplados aun 
    imeis = ["868428045359407","863576047563643"]
    #recorrer array de imei
    general_data=[]
    for imei in imeis :
        bd = bd_oficial(imei)
        print("jejej")
        print(bd)
        conforme_collection = collection(bd)
        notificacion_procesos =[]
        async for notificacion_proceso in conforme_collection.find({"imei": imei,"stateProcess":"5.0"},{"_id":0,"fecha":1,"relative_humidity":1,"co2_reading":1,"set_point_co2":1,"o2_reading":1,"return_air":1,
        "temp_supply_1":1,"set_point":1,"ethylene":1,"sp_ethyleno":1,"inyeccion_hora":1,"stateProcess":1,"power_state":1,"consumption_ph_1":1}
        ).sort({"fecha":1}).limit(10000):
            #print("oli")
            #fecha_ok=notificacion_proceso['fecha']
            notificacion_procesos.append(notificacion_proceso)
        #general_data.append({"imei":imei,"data":notificacion_procesos})

                # Si no hay datos, continuar
        if not notificacion_procesos:
            continue

        # 🔹 Detectar procesos por diferencia > 4h
        procesos_detectados = []
        proceso_actual = [notificacion_procesos[0]]

        for i in range(1, len(notificacion_procesos)):
            fecha_actual = datetime.fromisoformat(str(notificacion_procesos[i]["fecha"]))
            fecha_anterior = datetime.fromisoformat(str(notificacion_procesos[i - 1]["fecha"]))
            diff_horas = (fecha_actual - fecha_anterior).total_seconds() / 3600

            if diff_horas > 4:
                procesos_detectados.append(proceso_actual)
                proceso_actual = []

            proceso_actual.append(notificacion_procesos[i])

        if proceso_actual:
            procesos_detectados.append(proceso_actual)

        # 🔹 Crear resumen
        resumen_procesos = []
        for proceso in procesos_detectados:
            inicio = datetime.fromisoformat(str(proceso[0]["fecha"]))
            fin = datetime.fromisoformat(str(proceso[-1]["fecha"]))
            duracion_horas = round((fin - inicio).total_seconds() / 3600, 2)
            resumen_procesos.append({
                "imei": imei,
                "inicio_proceso": inicio.isoformat(),
                "fin_proceso": fin.isoformat(),
                "duracion_horas": duracion_horas,
                "total_registros": len(proceso),
            })

        general_data.append({
            "imei": imei,
            "procesos_detectados": resumen_procesos,
            "total_procesos": len(resumen_procesos)
        })

    return general_data


# --- Reglas y umbrales (ajústalos a tu operación) ---
PLAUSIBLE_RANGES = {
    "temp_supply_1": (-45, 40),       # ºC, máquinas de reefer (ajusta según setpoint)
    "return_air":    (-45, 40),       # ºC
    "relative_humidity": (0, 100),    # %
    "co2_reading":   (0, 100),        # %
    "o2_reading":    (0, 25),         # %
    "set_point":     (-40, 40),       # ºC
    "ethylene":      (0, 300),       # ppm (ajusta a tu sensor)
}

# Deltas improbables en ventana de 5 min (si rompe estos, lo marcamos None)
IMP_PROB_MAX_DELTA_5MIN = {
    "temp_supply_1": 10.0,    # ºC
    "return_air":    15.0,    # ºC (puede subir rápido por puerta abierta)
    "relative_humidity": 25.0, # %
    "co2_reading":   5.0,    # puntos %
    "o2_reading":     5.0,    # puntos %
    "set_point":      5.0,    # ºC (setpoint no suele cambiar tan brusco)
    "ethylene":     50.0,    # ppm
}

# Cambio “significativo” para NO colapsar a 15 min (preservar evento)
SIGNIFICANT_DELTA = {
    "temp_supply_1": 3.0,   # ºC
    "return_air":    3.0,   # ºC
    "relative_humidity": 10, # %
    "co2_reading":   2.0,   # puntos %
    "o2_reading":    2.0,   # puntos %
    "set_point":     1.0,   # ºC
    "ethylene":     30.0,   # ppm
}

FIFTEEN_MIN = timedelta(minutes=15)
FIVE_MIN = timedelta(minutes=5)

FIELDS_TO_PLOT = [
    "temp_supply_1", "return_air", "relative_humidity",
    "co2_reading", "o2_reading", "set_point", "ethylene"
]

def _in_plausible_range(field: str, value: Optional[float]) -> bool:
    if value is None:
        return True
    lo, hi = PLAUSIBLE_RANGES[field]
    return lo <= value <= hi

def _abs_delta(a: Optional[float], b: Optional[float]) -> float:
    if a is None or b is None:
        return 0.0
    return abs(a - b)

def sanitize_improbables(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Marca como None las lecturas 'improbables' para cada campo, usando:
      - rango plausible
      - salto imposible en < 5 minutos (comparado con vecino previo)
    Se asume records SORTED asc por fecha.
    """
    out = []
    prev: Optional[Dict[str, Any]] = None
    for r in records:
        r2 = dict(r)  # copy
        ts = _to_dt(r2["fecha"])
        for f in FIELDS_TO_PLOT:
            v = r2.get(f)
            if isinstance(v, (int, float)):
                v = float(v)
            else:
                v = None

            # rango plausible
            if not _in_plausible_range(f, v):
                r2[f] = None
                continue

            # salto improbable vs previo si dentro de 5 min
            if prev:
                prev_ts = _to_dt(prev["fecha"])
                if ts - prev_ts <= FIVE_MIN:
                    if _abs_delta(v, _safe_float(prev.get(f))) > IMP_PROB_MAX_DELTA_5MIN[f]:
                        r2[f] = None
        out.append(r2)
        prev = r2
    return out

def _safe_float(x) -> Optional[float]:
    try:
        return float(x)
    except Exception:
        return None

def _to_dt(s: Any) -> datetime:
    # s puede venir como datetime ya o string ISO
    return s if isinstance(s, datetime) else datetime.fromisoformat(str(s))

def downsample_with_significance(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Mantiene un punto cada 15 min *por defecto*,
    pero no colapsa si hay cambios significativos (umbral por campo) o si
    el punto es un máximo/mínimo local (para conservar la “forma” de eventos).
    """
    if not records:
        return records

    keep = [records[0]]
    last_kept = records[0]

    def is_extremum(idx: int, field: str) -> bool:
        # máximo/mínimo local: prev < cur > next o prev > cur < next
        if idx == 0 or idx == len(records) - 1:
            return False
        a = _safe_float(records[idx - 1].get(field))
        b = _safe_float(records[idx].get(field))
        c = _safe_float(records[idx + 1].get(field))
        if a is None or b is None or c is None:
            return False
        return (a < b > c) or (a > b < c)

    for i in range(1, len(records)):
        cur = records[i]
        t_last = _to_dt(last_kept["fecha"])
        t_cur = _to_dt(cur["fecha"])
        # ¿Hay delta significativo?
        significant = False
        for f in FIELDS_TO_PLOT:
            if _abs_delta(_safe_float(cur.get(f)), _safe_float(last_kept.get(f))) >= SIGNIFICANT_DELTA[f]:
                significant = True
                break

        # ¿Es un extremo local de alguna serie?
        extremum = any(is_extremum(i, f) for f in FIELDS_TO_PLOT)

        if (t_cur - t_last) >= FIFTEEN_MIN or significant or extremum:
            keep.append(cur)
            last_kept = cur

    return keep



def merge_zone_series_by_window(points: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Unifica la serie multi-IMEI por zona. Para campos normales hace promedio ignorando None.
    Para ethylene aplica la regla de compensación/min-bias por ventana de 5 min.
    'points' es una lista de {fecha, imei, ...campos...} ya saneados.
    """
    if not points:
        return []

    # 1) Agrupar por ventanas de 5 min (bucket por piso de 5 min)
    def bucket_start(ts: datetime) -> datetime:
        return ts.replace(second=0, microsecond=0) - timedelta(minutes=ts.minute % 5)

    buckets: Dict[datetime, List[Dict[str, Any]]] = {}
    for p in points:
        ts = _to_dt(p["fecha"])
        b = bucket_start(ts)
        buckets.setdefault(b, []).append(p)

    # 2) Combinar por bucket
    timeline = []
    for bts in sorted(buckets.keys()):
        group = buckets[bts]
        combined = {"fecha": bts.isoformat()}

        # Campos “promediables”
        for f in FIELDS_TO_PLOT:
            if f == "ethylene":
                # Regla especial
                vals = sorted([_safe_float(x.get("ethylene")) for x in group if _safe_float(x.get("ethylene")) is not None])
                if not vals:
                    combined["ethylene"] = None
                else:
                    m, M = vals[0], vals[-1]
                    d = M - m
                    base = round(m + 0.1 * d, 1)
                    # Pequeño “jitter” según cantidad de puntos
                    series = [base + 0.1 * i for i in range(len(vals))]
                    # Podríamos devolver solo un valor (promedio de “series”) o 1 punto representativo:
                    combined["ethylene"] = round(sum(series) / len(series), 1)
            else:
                vals = [_safe_float(x.get(f)) for x in group if _safe_float(x.get(f)) is not None]
                combined[f] = round(sum(vals) / len(vals), 2) if vals else None

        timeline.append(combined)

    return timeline


from motor.motor_asyncio import AsyncIOMotorCollection

MAX_DIFF_HORAS = 4
MAX_DIFF_ZONA_HORAS = 6  # si la brecha entre procesos > 6 h ⇒ nuevo bloque
async def upsert_procesos_maduracion_por_imei(
    imei: str,
    zona: str,
    limit: int = 1000
):
    """
    1) Lee N documentos no procesados (dato_ok no existe), stateProcess=5.0
    2) Detecta procesos por brecha > 4h
    3) Sanea series dentro de cada proceso y guarda/actualiza proceso_maduracion
    4) Marca dato_ok=1 en los documentos
    Retorna los procesos guardados/actualizados (con series saneadas).
    """
    bd = bd_oficial(imei)
    src: AsyncIOMotorCollection = collection(bd)
    proc_col = collection("proceso_maduracion")

    # 1) Traer datos pendientes (asc)
    docs = []
    async for d in src.find(
        {"imei": imei, "stateProcess": "5.0", 
        "$or": [
            {"dato_ok": {"$exists": False}},
            {"dato_ok": 0}
         ]},
        {"_id": 1, "fecha": 1, "relative_humidity": 1, "co2_reading": 1, "o2_reading": 1,
         "return_air": 1, "temp_supply_1": 1, "set_point": 1, "ethylene": 1, "inyeccion_hora": 1}
    ).sort("fecha", 1).limit(limit):
        docs.append(d)

    if not docs:
        return []

    # 2) Particionar por procesos (brechas > 4h)
    procesos: List[List[Dict[str, Any]]] = []
    cur = [docs[0]]
    for i in range(1, len(docs)):
        t_prev = _to_dt(docs[i-1]["fecha"])
        t_cur = _to_dt(docs[i]["fecha"])
        if (t_cur - t_prev).total_seconds() / 3600 > MAX_DIFF_HORAS:
            procesos.append(cur)
            cur = []
        cur.append(docs[i])
    if cur:
        procesos.append(cur)

    saved = []
    ids_to_mark = [d["_id"] for d in docs]

    for proc in procesos:
        inicio_dt = _to_dt(proc[0]["fecha"])
        fin_dt    = _to_dt(proc[-1]["fecha"])

        # 3) ¿Continúa el último proceso guardado?
        last = await proc_col.find_one({"imei": imei}, sort=[("fin_proceso", -1)])
        if last:
            last_fin = _to_dt(last["fin_proceso"])
            if (inicio_dt - last_fin) <= timedelta(hours=MAX_DIFF_HORAS):
                # Continuación: unir series
                # Traer serie previa, anexar nueva saneada y re-downsample
                prev_series = last.get("serie", [])
                # Sanear y downsample NUEVOS puntos del tramo que continúa
                new_series_raw = [{
                    "fecha": x["fecha"],
                    "temp_supply_1": _safe_float(x.get("temp_supply_1")),
                    "return_air": _safe_float(x.get("return_air")),
                    "relative_humidity": _safe_float(x.get("relative_humidity")),
                    "co2_reading": _safe_float(x.get("co2_reading")),
                    "o2_reading": _safe_float(x.get("o2_reading")),
                    "set_point": _safe_float(x.get("set_point")),
                    "ethylene": _safe_float(x.get("ethylene")),
                } for x in proc]

                new_sane = sanitize_improbables(new_series_raw)
                merged = prev_series + new_sane
                merged.sort(key=lambda x: _to_dt(x["fecha"]))
                merged_ds = downsample_with_significance(merged)

                await proc_col.update_one(
                    {"_id": last["_id"]},
                    {"$set": {
                        "fin_proceso": fin_dt.isoformat(),
                        "duracion_horas": round((fin_dt - _to_dt(last["inicio_proceso"])).total_seconds()/3600, 2),
                        "serie": merged_ds,
                        "zona": zona,
                        "updated_at": datetime.utcnow().isoformat(),
                    }}
                )
                saved.append({"imei": imei, "inicio_proceso": last["inicio_proceso"], "fin_proceso": fin_dt.isoformat()})
                continue

        # Proceso nuevo: sanear y downsample
        raw = [{
            "fecha": x["fecha"],
            "temp_supply_1": _safe_float(x.get("temp_supply_1")),
            "return_air": _safe_float(x.get("return_air")),
            "relative_humidity": _safe_float(x.get("relative_humidity")),
            "co2_reading": _safe_float(x.get("co2_reading")),
            "o2_reading": _safe_float(x.get("o2_reading")),
            "set_point": _safe_float(x.get("set_point")),
            "ethylene": _safe_float(x.get("ethylene")),
        } for x in proc]

        sane = sanitize_improbables(raw)
        sane.sort(key=lambda x: _to_dt(x["fecha"]))
        ds = downsample_with_significance(sane)

        await proc_col.insert_one({
            "imei": imei,
            "zona": zona,
            "inicio_proceso": inicio_dt.isoformat(),
            "fin_proceso": fin_dt.isoformat(),
            "duracion_horas": round((fin_dt - inicio_dt).total_seconds()/3600, 2),
            "total_registros": len(proc),
            "serie": ds,  # ← Serie saneada y comprimida (15m + eventos)
            "created_at": datetime.utcnow().isoformat()
        })
        saved.append({"imei": imei, "inicio_proceso": inicio_dt.isoformat(), "fin_proceso": fin_dt.isoformat()})

    # 4) Marcar como procesados
    await src.update_many({"_id": {"$in": ids_to_mark}}, {"$set": {"dato_ok": 1}})
    return saved

async def consolidar_procesos_zona_old(imeis: List[str], zona: str):
    proc_col = collection("proceso_maduracion")
    gen_col  = collection("proceso_maduracion_general")

    # 1️⃣ Traer procesos individuales ya saneados
    procs = []
    for imei in imeis:
        items = await proc_col.find(
            {"imei": imei, "zona": zona,
            "$or": [
                {"dato_ok": {"$exists": False}},
                {"dato_ok": 0}
                ]
            },
            {"_id": 0, "imei": 1, "inicio_proceso": 1, "fin_proceso": 1, "serie": 1}
        ).to_list(None)
        procs.extend(items)

    if not procs:
        return None

    # 2️⃣ Ordenar por inicio
    procs.sort(key=lambda x: _to_dt(x["inicio_proceso"]))

    # 3️⃣ Agrupar por bloques de tiempo (≤ 6 h entre fin-inicio)
    bloques = []
    bloque_actual = [procs[0]]

    for i in range(1, len(procs)):
        fin_prev = _to_dt(procs[i - 1]["fin_proceso"])
        inicio_act = _to_dt(procs[i]["inicio_proceso"])
        diff_horas = (inicio_act - fin_prev).total_seconds() / 3600

        if diff_horas <= MAX_DIFF_ZONA_HORAS:
            bloque_actual.append(procs[i])
        else:
            bloques.append(bloque_actual)
            bloque_actual = [procs[i]]

    if bloque_actual:
        bloques.append(bloque_actual)

    resultados = []

    # 4️⃣ Procesar cada bloque conjunto
    for bloque in bloques:
        inicio_general = min(_to_dt(p["inicio_proceso"]) for p in bloque)
        fin_general = max(_to_dt(p["fin_proceso"]) for p in bloque)
        imeis_bloque = list({p["imei"] for p in bloque})

        # Combinar todas las series de este bloque
        puntos = []
        for p in bloque:
            for row in p.get("serie", []):
                ts = _to_dt(row["fecha"])
                if inicio_general <= ts <= fin_general:
                    pt = dict(row)
                    pt["imei"] = p["imei"]
                    puntos.append(pt)

        puntos.sort(key=lambda x: _to_dt(x["fecha"]))

        # Unificar por ventana (5 min) y aplicar reglas (ethylene, promedios, etc.)
        merged = merge_zone_series_by_window(puntos)
        merged_ds = downsample_with_significance(merged)

        doc = {
            "zona": zona,
            "imeis": imeis_bloque,
            "inicio_general": inicio_general.isoformat(),
            "fin_general": fin_general.isoformat(),
            "duracion_horas": round((fin_general - inicio_general).total_seconds() / 3600, 2),
            "serie": merged_ds,
            "created_at": datetime.utcnow().isoformat()
        }

        await gen_col.insert_one(doc)
        resultados.append(doc)

    print(f"✅ {len(resultados)} bloques consolidados para zona {zona}")
    return resultados



def _to_dt(value):
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value))


async def consolidar_procesos_zona(imeis: List[str], zona: str):
    proc_col = collection("proceso_maduracion")
    gen_col  = collection("proceso_maduracion_general")

    # 1️⃣ Traer procesos individuales pendientes (dato_ok ausente o 0)
    procs = []
    for imei in imeis:
        items = await proc_col.find(
            {
                "imei": imei,
                "zona": zona,
                "$or": [
                    {"dato_ok": {"$exists": False}},
                    {"dato_ok": 0}
                ]
            },
            {"_id": 1, "imei": 1, "inicio_proceso": 1, "fin_proceso": 1, "serie": 1}
        ).to_list(None)
        procs.extend(items)

    if not procs:
        print(f"⚠️ No hay procesos pendientes en zona {zona}")
        return None

    # 2️⃣ Ordenar por inicio
    procs.sort(key=lambda x: _to_dt(x["inicio_proceso"]))

    # 3️⃣ Agrupar por bloques de tiempo (≤ 6 h entre fin e inicio)
    bloques = []
    bloque_actual = [procs[0]]

    for i in range(1, len(procs)):
        fin_prev = _to_dt(procs[i - 1]["fin_proceso"])
        inicio_act = _to_dt(procs[i]["inicio_proceso"])
        diff_horas = (inicio_act - fin_prev).total_seconds() / 3600

        if diff_horas <= MAX_DIFF_ZONA_HORAS:
            bloque_actual.append(procs[i])
        else:
            bloques.append(bloque_actual)
            bloque_actual = [procs[i]]

    if bloque_actual:
        bloques.append(bloque_actual)

    resultados = []

    # 4️⃣ Procesar y consolidar cada bloque
    for bloque in bloques:
        inicio_general = min(_to_dt(p["inicio_proceso"]) for p in bloque)
        fin_general = max(_to_dt(p["fin_proceso"]) for p in bloque)
        imeis_bloque = list({p["imei"] for p in bloque})

        # Combinar todas las series del bloque
        puntos = []
        for p in bloque:
            for row in p.get("serie", []):
                ts = _to_dt(row["fecha"])
                if inicio_general <= ts <= fin_general:
                    pt = dict(row)
                    pt["imei"] = p["imei"]
                    puntos.append(pt)

        puntos.sort(key=lambda x: _to_dt(x["fecha"]))

        # Fusionar y muestrear (según tus funciones)
        merged = merge_zone_series_by_window(puntos)
        merged_ds = downsample_with_significance(merged)

        # Crear documento general consolidado
        doc = {
            "zona": zona,
            "imeis": imeis_bloque,
            "inicio_general": inicio_general.isoformat(),
            "fin_general": fin_general.isoformat(),
            "duracion_horas": round((fin_general - inicio_general).total_seconds() / 3600, 2),
            "serie": merged_ds,
            "created_at": datetime.utcnow().isoformat()
        }

        await gen_col.insert_one(doc)
        resultados.append(doc)

        # 5️⃣ Actualizar procesos individuales del bloque → dato_ok = 1
        ids_actualizar = [p["_id"] for p in bloque if "_id" in p]
        if ids_actualizar:
            result = await proc_col.update_many(
                {"_id": {"$in": ids_actualizar}},
                {"$set": {"dato_ok": 1, "updated_at": datetime.utcnow().isoformat()}}
            )
            print(f"🟢 Procesos marcados como dato_ok=1: {result.modified_count}")

    print(f"✅ {len(resultados)} bloques consolidados para zona {zona}")
    return resultados


async def procesar_data_madurador_miami():
    """
    Procesa lecturas de maduradores de la zona MIAMI:
    - Detecta procesos de maduración por IMEI
    - Sanea datos improbables
    - Crea/actualiza procesos en proceso_maduracion
    - Marca dato_ok=1 en lecturas procesadas
    - Consolida datos multi-IMEI en proceso_maduracion_general
    """
    imeis = ["868428045359407", "863576047563643"]
    zona = "MIAMI"
    general_data = []

    # ==========================================================
    # 1️⃣ Procesamiento por IMEI individual
    # ==========================================================
    for imei in imeis:
        print(f"Analizando IMEI {imei} en zona {zona}...")
        procesos_guardados = await upsert_procesos_maduracion_por_imei(imei, zona, limit=10000)
        general_data.append({
            "imei": imei,
            "procesos_registrados": len(procesos_guardados),
            "detalle": procesos_guardados
        })

    # ==========================================================
    # 2️⃣ Consolidación general por zona
    # ==========================================================
    print(f"Consolidando procesos por zona {zona} ...")
    proceso_general = await consolidar_procesos_zona(imeis, zona)

    # ==========================================================
    # 3️⃣ Resumen final
    # ==========================================================
    resumen = {
        "zona": zona,
        "imeis_analizados": imeis
        #"procesos_individuales": general_data,
        #"proceso_general": proceso_general
    }

    print("✅ Procesamiento completo de madurador MIAMI")
    return to_jsonable(resumen)


def to_jsonable(data):
    """Convierte ObjectId y datetime a tipos JSON-compatibles (recursivamente)."""
    from apiok.serialize import json_safe

    return json_safe(data)


async def procesos_madurador(ztrack_data: dict) -> dict: 
    #conforme =str(ztrack_data['imei'])
    print("*****jejejej***")
    print(ztrack_data)
    conforme_collection = collection("proceso_maduracion")
    fecha_inicio = convertir_fecha_inicio(ztrack_data['fecha_inicio']) if ztrack_data['fecha_inicio'] else datetime.now() - timedelta(days=7)
    fecha_fin = convertir_fecha_fin(ztrack_data['fecha_fin']) if ztrack_data['fecha_fin'] else datetime.now()
    print("*****jejejej***")
    print(fecha_inicio)
    print(fecha_fin)
    print("*****jejejej***")
    query = {"inicio_proceso": {"$gte": fecha_inicio, "$lte": fecha_fin},
            "fin_proceso": {"$gte": fecha_inicio, "$lte": fecha_fin}}
  
    notificacion_procesos=[]
    async for notificacion_proceso in conforme_collection.find(query,{"serie":0}).sort({"fecha":-1}).limit(ztrack_data['limit']):
        #fecha_ok=notificacion_proceso['fecha']
        notificacion_proceso['_id'] = str(notificacion_proceso['_id'])
        notificacion_procesos.append(notificacion_proceso)

    res = {
        "start_date": fecha_inicio,
        "end_date": fecha_fin,
        "limit": ztrack_data['limit'],
        "data": notificacion_procesos,
        "total_registration": len(notificacion_procesos)
    }
    return res  


from statistics import mean
from datetime import datetime

def procesar_serie_con_fechas(data):
    serie = data.get("serie", [])
    campos = [
        "temp_supply_1",
        "return_air",
        "relative_humidity",
        "co2_reading",
        "o2_reading",
        "set_point",
        "ethylene"
    ]

    # Extraer las fechas (todas las válidas)
    fechas = [
        item["fecha"]
        for item in serie
        if "fecha" in item 
    ]

    resultado = {"fechas": fechas}

    for campo in campos:
        valores = [
            item[campo]
            for item in serie
            if campo in item and isinstance(item[campo], (int, float))
        ]

        if valores:
            resultado[campo] = {
                "valores": valores,
                "min": min(valores),
                "max": max(valores),
                "promedio": round(mean(valores), 2)
            }
        else:
            resultado[campo] = {
                "valores": [],
                "min": None,
                "max": None,
                "promedio": None
            }

    return resultado


async def get_proceso(id: str) -> dict:
    conforme_collection = collection("proceso_maduracion")
    notificacion_proceso = await conforme_collection.find_one({"_id": ObjectId(id)},{"_id":0})
    #if notificacion_proceso:
        #notificacion_proceso = to_jsonable(notificacion_proceso)
    proceso_con_fechas = procesar_serie_con_fechas(notificacion_proceso)
    #quitar "serie" original y agregar la procesada
    notificacion_proceso.pop("serie", None)
    notificacion_proceso["serie_procesada"] = proceso_con_fechas
    #notificacion_procesos=[]
    return notificacion_proceso

def validar_estado_maquina(relative_humidity,power_state):
    power_state_real = 1
    #evaluar si power_state es None
    if power_state is None and relative_humidity is  None:
        power_state_real = -1
    elif power_state == 0 :
        #relative_humidity es mayor a 0 y o igual a 100
        if relative_humidity is not None and (relative_humidity >= 0 and relative_humidity <= 100):
            power_state_real = 1
        else : 
            power_state_real = 0
    return power_state_real

def procesar_temperatura(sensor,set_point,rango=[5,5]):
    #validar rango es un array de dos numeros decimales [rango_bajo,rango_alto] , sino usar [5,5]
    if not isinstance(rango, list) or len(rango) != 2 or not all(isinstance(x, (int, float)) for x in rango):
        rango = [5, 5]
    # verificar que valor de sensor este dentro del rango de set_point - rango[0] y set_point + rango[1]
    limite_inferior = set_point - rango[0]
    limite_superior = set_point + rango[1]
    if limite_inferior <= sensor <= limite_superior:
        estado = True
    else:
        estado = False  
    return estado



async def proceso_monitoreo(evento_telemetria,trama):
    #validar que exista trama['power_state'] sino completar con 
    if 'fecha' not in trama:
        trama['fecha'] = None
    if 'power_state' not in trama:
        trama['power_state'] = None
    #validar que exista trama['relative_humidity'] sino completar con None
    if 'relative_humidity' not in trama:
        trama['relative_humidity'] = None
    power_state_real = validar_estado_maquina(trama['relative_humidity'],trama['power_state'])
    if power_state_real == -1 or trama['fecha'] is None:
        return "sin proceso"
    
    # verificar si existe evento_telemetria['estado_on_off'] , sino existe poner NOne
    estado_on_off = evento_telemetria.get('estado_on_off', None)
    #sector para evaluar encendido/apagado de reefer
    if estado_on_off is None : 
        #actualizar "evento_telemetria" con estado_on_off = 0 ,"hora_ultimo_dato" trama['fecha'] con  y salir
        return "sin proceso"
    if power_state_real == 0 :
        if estado_on_off == 0 :
            #quiero decir que la maquina estuvo apagada y sigue apagada
            #actualizar  evento_telemetria["ultima_hora_apagado"] , evento_telemetria["hora_ultimo_dato"] con  trama['fecha'] y salir
            return "sigue apagada"
        elif estado_on_off == 1 :
            #quiero decir que la maquina estuvo encendida y se apago
            #construir trama de rangos_encendidos  [evento_telemetria["hora_encendido_inicio"], trama['fecha']] y agregamos este array al array de  evento_telemetria["rangos_encendidos"] 
            #actualizar  evento_telemetria["estado_on_off"] = 0 , 
            #actualizamos evento_telemetria["hora_apagado_inicio"] , evento_telemetria["hora_ultimo_dato"] con  trama['fecha'] y salir
            return "se apago"
    elif power_state_real == 1 :
        if estado_on_off == 1 :
            #quiero decir que la maquina estuvo encendida y sigue encendida
            #actualizar  evento_telemetria["hora_ultimo_dato"] con  trama['fecha'] 
            mensaje =   "sigue encendida"
        elif estado_on_off == 0 :
            #quiero decir que la maquina estuvo apagada y se encendio
            #actualizar  evento_telemetria["estado_on_off"] = 1 , 
            #construir trama de rangos_apagados [evento_telemetria["hora_apagado_inicio"], trama['fecha']] y agregamos este array al array de  evento_telemetria["rangos_apagados"] 
            #actualizamos evento_telemetria["hora_encendido_inicio"] , evento_telemetria["hora_ultimo_dato"] con  trama['fecha'] 
            mensaje =  "se encendio" 
    #sector para evaluar temperatura en rango   
    if 'set_point' not in trama:
        trama['set_point'] = None
    if 'return_air' not in trama:
        trama['return_air'] = None
    if 'temp_supply_1' not in trama:
        trama['temp_supply_1'] = None
    if 'rango_temperatura' not in evento_telemetria:
        evento_telemetria['rango_temperatura'] = None
    if 'estado_temperatura' not in evento_telemetria:
        evento_telemetria['estado_temperatura'] = None
    if 'control_rango_temperatura' not in evento_telemetria:
        evento_telemetria['control_rango_temperatura'] = None
    if trama['set_point']is None :
        #salir pues no hay control 
        mensaje ="sin control de temperatura"
    else : 
        if trama['return_air'] is None or evento_telemetria['rango_temperatura'] is None :
            if trama['temp_supply_1'] is None :
                #salir pues no hay posibilidad de control
                mensaje = "sin posibilidad de control"
            else :
                if trama['control_rango_temperatura'] :
                    temperatura_procesada = procesar_temperatura(trama['return_air'],trama['set_point'],evento_telemetria['rango_temperatura'])
                else :
                    temperatura_procesada = procesar_temperatura(trama['return_air'],trama['set_point'])
        else : 
            if trama['control_rango_temperatura'] :
                temperatura_procesada = procesar_temperatura(trama['return_air'],trama['set_point'],evento_telemetria['rango_temperatura'])
            else :
                temperatura_procesada = procesar_temperatura(trama['return_air'],trama['set_point'])
    if temperatura_procesada :
        if evento_telemetria['estado_temperatura'] is None :
            m="ok" #para que no de error 
            # actualizar  trama['estado_temperatura'] a 1
        elif evento_telemetria['estado_temperatura'] ==0 : 
            m="ok" #para que no de error 

            # significa que estaba fuera de rango  y ahora volvio  a rango 
            #construir trama de temperatura_fail [evento_telemetria["hora_temperatura_fail_inicio"], trama['fecha']] y agregamos este array al array de  evento_telemetria["temperatura_fail"] 
            #actualizamos evento_telemetria["estado_temperatura"] a 1 
    else : 
        if evento_telemetria['estado_temperatura'] is None :
            m="ok" #para que no de error 

            # actualizar  trama['estado_temperatura'] a 0
        elif evento_telemetria['estado_temperatura'] ==1 : 
            m="ok" #para que no de error 

            # significa que estaba en rango  y ahora esta fuera de rango la temperatura 
            # actualizar evento_telemetria["hora_temperatura_fail_inicio"] al dato de trama['fecha'] 
            #actualizamos evento_telemetria["estado_temperatura"] a 0 
        elif evento_telemetria['estado_temperatura'] ==0 :
            m="ok" #para que no de error 

            #significa que estaba fuera de rango y sigue fuera de rango  
            # actualizar evento_telemetria["ultima_hora_temperatura_fail"] al dato de trama['fecha']
    #sector para evaluar el compresor
    if 'estado_compresor' not in evento_telemetria:
        evento_telemetria['estado_compresor'] = None
    if 'compress_coil_1' not in trama:
        trama['compress_coil_1'] = None
    if 'compresor_fail' not in evento_telemetria:
        evento_telemetria['compresor_fail'] = 95
    if trama['compress_coil_1'] is None:
        #sin posibilidad de control , salir 
        return "sin control de compresor"
    else :
        if trama['compress_coil_1'] >=evento_telemetria['compresor_fail'] :
            if evento_telemetria['estado_compresor'] is None : 
                m="ok" #para que no de error 
                #actualizar evento_telemetria['estado_compresor'] a 0 
                #actualizar evento_telemetria['hora_compresor_fail_inicio'] con trama['fecha']
            if evento_telemetria['estado_compresor'] ==0 :
                m="ok" #para que no de error 
                # quiere decir que compresor esta caliente y sigue caliente
                #actualizar evento_telemetria['ultima_hora_compresor_fail'] con trama['fecha']
            elif evento_telemetria['estado_compresor'] ==1 :
                m="ok" #para que no de error 
                # quiere decir que el compresor estaba bien y ahora esta caliente
                #actualizar evento_telemetria['estado_compresor'] a 0 
                #actualizar evento_telemetria['hora_compresor_fail_inicio'] con trama['fecha']
        else : 
            if evento_telemetria['estado_compresor'] is None : 
                m="ok" #para que no de error 
                #actualizar evento_telemetria['estado_compresor'] a 1 
            elif evento_telemetria['estado_compresor'] ==0 :
                m="ok" #para que no de error 
                # quiere decir que compresor estaba caliente y ahora esta bien
                #actualizar evento_telemetria['estado_compresor'] a 1 
                #construir trama de compresor_caliente [evento_telemetria["hora_compresor_fail_inicio"], trama['fecha']] y agregamos este array al array de  evento_telemetria["compresor_caliente"] 

    #sector para evaluar duplicado   
    if 'estado_duplicado' not in evento_telemetria:
        evento_telemetria['estado_duplicado'] = None
    if 'ambient_air' not in trama:
        trama['ambient_air'] = None
    if 'valor_ambiente' not in evento_telemetria:
        evento_telemetria['valor_ambiente'] = None
    if trama['ambient_air'] is None :
        #sin posibilidad de control , salir 
        return "sin control de duplicado"
    else :
        if evento_telemetria['valor_ambiente'] is None :
            m="ok" #para que no de error 
            #Actualizar evento_telemetria['valor_ambiente'] con trama['ambient_air'] 
            #Actualizar evento_telemetria['hora_duplicado_inicio'] con trama['fecha'] 
        else : 
            if evento_telemetria['valor_ambiente']== trama['ambient_air'] :
                m="ok" #para que no de error 
                #Actualizar evento_telemetria['ultima_hora_duplicado'] con trama['fecha'] 
                
                # validar si la diferencia entre el inicio y el final es mayor a 10 minutos 
                if trama['fecha'] - evento_telemetria['hora_duplicado_inicio'] >15 :
                    m="ok" #para que no de error 
                    #actualizar evento_telemetria['estado_duplicado'] a 1 .
                elif trama['fecha'] - evento_telemetria['hora_duplicado_inicio'] >60 :
                    m="ok" #para que no de error 
                    #mas de 60 minutos de duplicados enviar comando reset .(no sin antes comprobar que no se haya envia este comando hace 10 minutos)
            else :
                m="ok" #para que no de error 
                # poner evento_telemetria['valor_ambiente'] y evento_telemetria['estado_duplicado'] a a None

    #sector para control de defrost 
    if 'ambient_air' not in trama:
        trama['ambient_air'] = None           


#si fecha_inicial y fecha_final son None, buscar los datos oficiales de las ultimas 12 horas
async def buscar_datos_oficiales(imei:str, fecha_inicial:str, fecha_final:str):
    #validar que fecha_inicial y fecha_final sean fechas validas con este fromato AAAA-MM-DD_HH-MM-SS
    
    formato = "%Y-%m-%d_%H-%M-%S"
    if fecha_inicial is None:
        #entender que la fecha actual esta en gtm-5
        #poner la fecha actual en gtm-5
        fecha_inicial = datetime.now(GMT5) - timedelta(hours=12)
    else:
        try:
            fecha_inicial = datetime.strptime(fecha_inicial, formato)
        except ValueError:
            return "Formato de fecha inválido"
    if fecha_final is None:
        #poner la fecha actual en gtm-5
        fecha_final = datetime.now(GMT5)
    else:
        try:
            fecha_final = datetime.strptime(fecha_final, formato)
        except ValueError:
            return "Formato de fecha inválido"

    coll_oficial = collection(bd_oficial(imei))
    res = []
    #contar datos entre fecha_inicial y fecha_final
    total_datos = await coll_oficial.count_documents({"fecha": {"$gte": fecha_inicial, "$lte": fecha_final}})
    print(f"Total de datos entre {fecha_inicial} y {fecha_final}: {total_datos}")
    #si es mayor a 0, buscar los datos entre fecha_inicial y fecha_final
    if total_datos > 0:
        async for dato in coll_oficial.find({"fecha": {"$gte": fecha_inicial, "$lte": fecha_final}},{"_id": 0,"lecturas_erradas":0}).sort({"fecha": -1}):
            res.append(dato)
    else:
        return "No hay datos entre las fechas"
    crear_json = {
        "imei": imei,
        "fecha_inicial": fecha_inicial,
        "fecha_final": fecha_final,
        "total_datos": total_datos,
        "datos": res
    }
    return crear_json


#manejarr IMEI_VALIDOS y UNIT_VALIDOS como ruta para ingresar ,editar y eliminar IMEI_VALIDOS y UNIT_VALIDOS
# y deben estra relacionados un IMEI debe pedir su UNIT  , para que luego estos datos sean consultados por 
#la funcion comando_control

#async def agregar_imei_valido(imei:str, unit:str):
    

async def comando_control(imei:str, tipo:str = None, dato:str = None):
    #compobar que unir sea
    IMEI_VALIDOS=["MEX1001","MEX1002","MEX2001","MEX2002","MEX3001","NEWY2001","NEWY1001"]
    UNIT_VALIDOS=["UNIT111","UNIT222","UNIT333","UNIT444","UNIT555","UNIT111","UNIT111"]

    
    #convertir a tipo msi vine 1 en "1"
    tipo = str(tipo)
    TIPO_VALIDOS=["0","1","2","3","4","5","6","7","8","9","10","11"]
    #comprobar que imei este en IMEI_VALIDOS
    comandos_insertar = []
    if imei not in IMEI_VALIDOS:
        return "IMEI inválido"
    #comprobar que tipo este en UNIT_VALIDOS
    if tipo not in TIPO_VALIDOS:
        return "Tipo inválido JAJA"
    fet = _ahora_naive_gmt5()
    #ztrack_data['fecha_creacion'] = fet
    if tipo == "0":
        #la posicion del imei en IMEI_VALIDOS es la posicion del unit en UNIT_VALIDOS
        unit = IMEI_VALIDOS.index(imei)
        unit_2 = UNIT_VALIDOS[unit]
        comando = unit_2+"_GET_ETILENO"
        ztrack_data ={
            "imei": imei,
            "comando": comando,
            "dispositivo": unit_2,
            "evento": "Lectura de Sensor de Etileno",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": 0,
            "fecha_creacion": fet
        }
        comandos_insertar.append(ztrack_data)
    elif tipo == "1":
        unit = IMEI_VALIDOS.index(imei)
        unit_2 = UNIT_VALIDOS[unit]
        comando = unit_2+"_Trama_Write(0,"+dato+",100)"
        ztrack_data ={
            "imei": imei,
            "comando": comando,
            "dispositivo": unit_2,
            "evento": "Cambio de Temperatura",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": dato,
            "fecha_creacion": fet
        }
        comandos_insertar.append(ztrack_data)
    elif tipo == "2":
        unit = IMEI_VALIDOS.index(imei)
        unit_2 = UNIT_VALIDOS[unit]
        comando = unit_2+"_Trama_Write(8,1,1)"
        ztrack_data ={
            "imei": imei,
            "comando": comando,
            "dispositivo": unit_2,
            "evento": "habilita control de humedad",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": 1,
            "fecha_creacion": fet
        }
        comandos_insertar.append(ztrack_data)
        comando_2 = unit_2+"_Trama_Write(4,"+dato+",100)"
        ztrack_data_2 ={
            "imei": imei,
            "comando": comando_2,
            "dispositivo": unit_2,
            "evento": "cambiar setpoint de humedad",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": dato,
            "fecha_creacion": fet
        }
        comandos_insertar.append(ztrack_data_2)

    elif tipo == "3":
        unit = IMEI_VALIDOS.index(imei)
        unit_2 = UNIT_VALIDOS[unit]
        comando = unit_2+"_Trama_Write(9,2,1)"
        ztrack_data ={
            "imei": imei,
            "comando": comando,
            "dispositivo": unit_2,
            "evento": "habilitar el afam + ",
            "user": "DESDE SERVIDOR MANUAL",

            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": dato
        }
        comandos_insertar.append(ztrack_data)
        comando_2 = unit_2+"_Trama_Write(3,"+dato+",100)"
        ztrack_data_2 ={
            "imei": imei,
            "comando": comando_2,
            "dispositivo": unit_2,
            "evento": "cambiar setpoint de co2",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,

            "tipo": tipo,
            "dato": dato,
            "fecha_creacion": fet
        }
        comandos_insertar.append(ztrack_data_2)
    elif tipo == "4":
        unit = IMEI_VALIDOS.index(imei)
        unit_2 = UNIT_VALIDOS[unit]
        comando = unit_2+"_Trama_Write(30,"+dato+",1)"
        ztrack_data ={
            "imei": imei,
            "comando": comando,
            "dispositivo": unit_2,
            "evento": "parar la maquina STOP PLANT",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": dato,
            "fecha_creacion": fet
        }
        comandos_insertar.append(ztrack_data)
    elif tipo == "5":
        unit = IMEI_VALIDOS.index(imei)
        unit_2 = UNIT_VALIDOS[unit]
        comando = unit_2+"_RELE(1,"+dato+")"
        ztrack_data ={
            "imei": imei,
            "comando": comando,
            "dispositivo": unit_2,
            "evento": "inyectar etileno",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": dato,
            "fecha_creacion": fet
        }
        comandos_insertar.append(ztrack_data)
    
    elif tipo == "6":
        unit = IMEI_VALIDOS.index(imei)
        unit_2 = UNIT_VALIDOS[unit]
        comando = unit_2+"_Trama_Write(9,1,1)"
        ztrack_data ={
            "imei": imei,
            "comando": comando,
            "dispositivo": unit_2,
            "evento": "habilitar el afam + ",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": dato
        }
        comandos_insertar.append(ztrack_data)
        comando_2 = unit_2+"_Trama_Write(5,"+dato+",1)"
        ztrack_data_2 ={
            "imei": imei,
            "comando": comando_2,
            "dispositivo": unit_2,
            "evento": "aperturar el afam en  cfm ",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": dato,
            "fecha_creacion": fet
        }
        comandos_insertar.append(ztrack_data_2)
    elif tipo == "7":
        unit = IMEI_VALIDOS.index(imei)
        unit_2 = UNIT_VALIDOS[unit]
        comando = unit_2+"_H_REPOSO:"+dato+"*"
        ztrack_data ={
            "imei": imei,
            "comando": comando,
            "dispositivo": unit_2,
            "evento": "CONFIGURAR COMPRESOR PARA QUE DESCANSE ",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": dato,
            "fecha_creacion": fet
        }
        comandos_insertar.append(ztrack_data)
    elif tipo == "8":
        unit = IMEI_VALIDOS.index(imei)
        unit_2 = UNIT_VALIDOS[unit]
        comando = unit_2+"_Trama_Write(21,1,1)"
        ztrack_data ={
            "imei": imei,
            "comando": comando,
            "dispositivo": unit_2,
            "evento": "DEFROST A DISTANCIA ",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": dato,
            "fecha_creacion": fet
        }
        comandos_insertar.append(ztrack_data)
    elif tipo == "9":
        unit = IMEI_VALIDOS.index(imei)
        unit_2 = UNIT_VALIDOS[unit]
        comando = unit_2+"_Trama_Write(26,"+dato+",1)"
        ztrack_data ={
            "imei": imei,
            "comando": comando,
            "dispositivo": unit_2,
            "evento": "eliminar alarma",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": dato,
            "fecha_creacion": fet
        }
        comandos_insertar.append(ztrack_data)
    elif tipo == "10":
        unit = IMEI_VALIDOS.index(imei)
        dato=int(int(dato)/2)
        unit_2 = UNIT_VALIDOS[unit]
        comando = unit_2+"_Trama_Write(30,"+str(dato)+",1)"
        ztrack_data ={
            "imei": imei,
            "comando": comando,
            "dispositivo": unit_2,
            "evento": "mandar stoplan",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": dato,
            "fecha_creacion": fet
        }
        comandos_insertar.append(ztrack_data)

    elif tipo == "11":
        unit = IMEI_VALIDOS.index(imei)
        unit_2 = UNIT_VALIDOS[unit]
        comando = unit_2+"_Trama_Write(10,"+str(dato)+",1)"
        ztrack_data ={
            "imei": imei,
            "comando": comando,
            "dispositivo": unit_2,
            "evento": "cambiar modo de control",
            "user": "DESDE SERVIDOR MANUAL",
            "receta": "SIN_RECETA",
            "estado": 1,
            "tipo": tipo,
            "dato": dato,
            "fecha_creacion": fet
        }
        comandos_insertar.append(ztrack_data)
    else :
        return "Tipo inválido"
    control_collection = collection(bd_gene("control"))
    await _cancelar_comandos_pendientes_control(imei, fet)
    print("comandos_insertar")
    print(comandos_insertar)
    for comando in comandos_insertar:
        await control_collection.insert_one(comando)
    return "Comandos insertados"


# --- Proyecto Driscoll / Túnel OB (PROYECTO_TUNEL_OB) ---

DRISCOLL_IMEI = "PROYECTO_TUNEL_OB"
DRISCOLL_PROCESO_KEY = "PROYECTO_TUNEL_OB"

DRISCOLL_DISPOSITIVOS_VALIDOS = frozenset({
    "TUNEL111", "TUNEL222", "TUNEL333", "TUNEL444", "TUNEL555",
    "AREA111", "AREA222", "AREA333",
})

DRISCOLL_ETIQUETAS_D1 = [
    "T_Suministro", "T_Retorno", "T_Evaporador", "T_Condensador", "T_Compresor",
    "T_Ambiente", "T_Usda1", "T_Usda2", "T_Usda3", "T_Usda4",
    "P_Humedad", "V_Voltaje", "T_Setpoint", "T_PowerState",
]

DRISCOLL_CAMPOS_TEMP = frozenset({
    "T_Suministro", "T_Retorno", "T_Evaporador", "T_Condensador", "T_Compresor",
    "T_Ambiente", "T_Usda1", "T_Usda2", "T_Usda3", "T_Usda4",
})
DRISCOLL_TEMP_MIN = -40.0
DRISCOLL_TEMP_MAX = 130.0

def _valor_temp_driscoll_valido(valor: Any, campo: str) -> Any:
    """Temperaturas fuera de [-40, 130] se tratan como nulo para UI y gráficas."""
    if campo not in DRISCOLL_CAMPOS_TEMP:
        return valor
    if valor is None:
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    if numero < DRISCOLL_TEMP_MIN or numero > DRISCOLL_TEMP_MAX:
        return None
    return valor


def _sanitizar_fila_driscoll(fila: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(fila)
    for campo in DRISCOLL_CAMPOS_TEMP:
        if campo in out:
            out[campo] = _valor_temp_driscoll_valido(out[campo], campo)
    return out


DRISCOLL_LIMITE_POR_EJECUCION = 500
DRISCOLL_LIVE_COLECCION = "GENERAL_live"


def _parse_fecha_driscoll(valor: Any) -> Optional[datetime]:
    """Normaliza fecha de trama (datetime, ISO string o BSON $date)."""
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.replace(tzinfo=None) if valor.tzinfo else valor
    if isinstance(valor, dict) and "$date" in valor:
        return _parse_fecha_driscoll(valor["$date"])
    if isinstance(valor, str):
        texto = valor.strip().replace("Z", "+00:00")
        try:
            dt = datetime.fromisoformat(texto)
            return dt.replace(tzinfo=None) if dt.tzinfo else dt
        except ValueError:
            return None
    return None


def _fecha_trama_driscoll(dato: Dict[str, Any]) -> Optional[datetime]:
    """Fecha de la trama original (prioridad: fecha → received_at → batch_processed_at)."""
    for campo in ("fecha", "received_at", "batch_processed_at"):
        parsed = _parse_fecha_driscoll(dato.get(campo))
        if parsed is not None:
            return parsed
    return None


def _armar_grafica_driscoll(registros: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Series temporales alineadas por fecha para Chart.js / gráficas."""
    fechas: List[str] = []
    series: Dict[str, List[Any]] = {et: [] for et in DRISCOLL_ETIQUETAS_D1}

    for row in registros:
        f = row.get("fecha_iso") or row.get("fecha")
        if isinstance(f, datetime):
            fechas.append(f.isoformat())
        elif f is not None:
            fechas.append(str(f))
        else:
            fechas.append("")

        for etiqueta in DRISCOLL_ETIQUETAS_D1:
            series[etiqueta].append(_valor_temp_driscoll_valido(row.get(etiqueta), etiqueta))

    return {
        "fechas": fechas,
        "series": series,
        "campos": list(DRISCOLL_ETIQUETAS_D1),
        "puntos": len(fechas),
    }


def bd_gene_driscoll_general(dispositivo: str) -> str:
    """Colección destino: GENERAL_TUNEL333, GENERAL_AREA111, etc."""
    return f"GENERAL_{dispositivo}"


def _serializar_fila_driscoll(fila: Dict[str, Any]) -> Dict[str, Any]:
    """Convierte fechas a ISO para respuesta API."""
    if not fila:
        return fila
    out = _sanitizar_fila_driscoll(dict(fila))
    for campo in ("fecha", "fecha_trama", "fecha_iso", "creado_at", "actualizado_at", "actualizado_live_at"):
        val = out.get(campo)
        if isinstance(val, datetime):
            out[campo] = val.isoformat()
    return out


def _colecciones_driscoll_origen() -> List[str]:
    """Colecciones TK del proyecto: mes actual y anterior (datos pueden cruzar mes)."""
    ahora = datetime.now()
    nombres: List[str] = []
    for offset in (0, 1):
        mes = ahora.month - offset
        anio = ahora.year
        if mes <= 0:
            mes += 12
            anio -= 1
        nombres.append(f"TK_{DRISCOLL_IMEI}_{mes:02d}_{anio}")
    return nombres


def _filtro_pendientes_driscoll() -> Dict[str, Any]:
    """
    Pendiente = aún no procesado por pipeline Driscoll.
    No depende solo de estado=1 (muchas tramas llegan con estado=2 del batch de ingesta).
    """
    return {
        "i": DRISCOLL_IMEI,
        "driscoll_procesado_at": {"$exists": False},
    }


async def _contar_pendientes_driscoll() -> Dict[str, Any]:
    filtro = _filtro_pendientes_driscoll()
    por_coleccion: Dict[str, int] = {}
    total = 0
    for nombre in _colecciones_driscoll_origen():
        n = await collection(nombre).count_documents(filtro)
        por_coleccion[nombre] = n
        total += n
    return {"total": total, "por_coleccion": por_coleccion}


def _plantilla_driscoll_nula() -> Dict[str, Any]:
    """Las 14 etiquetas siempre presentes; valor null si no hay dato válido."""
    return {etiqueta: None for etiqueta in DRISCOLL_ETIQUETAS_D1}


def _parsear_hex_driscoll(valor: str) -> Optional[int]:
    if valor is None:
        return None
    texto = str(valor).strip()
    if not texto:
        return None
    try:
        return int(texto, 16)
    except ValueError:
        return None


def decodificar_d1_driscoll(d1_csv: Optional[str]) -> Dict[str, Any]:
    """
    Convierte d1 CSV hex a JSON con las 14 etiquetas.
    Campos faltantes o hex inválido → null. Nunca omite etiquetas.
    Todos los campos excepto T_PowerState se dividen entre 10.
    """
    resultado = _plantilla_driscoll_nula()

    if not d1_csv or not str(d1_csv).strip():
        return resultado

    partes = [p.strip() if p is not None else "" for p in str(d1_csv).split(",")]
    if len(partes) < len(DRISCOLL_ETIQUETAS_D1):
        partes.extend([""] * (len(DRISCOLL_ETIQUETAS_D1) - len(partes)))
    elif len(partes) > len(DRISCOLL_ETIQUETAS_D1):
        partes = partes[: len(DRISCOLL_ETIQUETAS_D1)]

    for etiqueta, raw in zip(DRISCOLL_ETIQUETAS_D1, partes):
        entero = _parsear_hex_driscoll(raw)
        if entero is None:
            resultado[etiqueta] = None
            continue
        if etiqueta == "T_PowerState":
            resultado[etiqueta] = entero
        else:
            resultado[etiqueta] = round(entero / 10.0, 1)

    return resultado


def _construir_documento_driscoll(dato: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    dispositivo = (dato.get("d4") or "").strip().upper()
    d1 = dato.get("d1")

    if dispositivo not in DRISCOLL_DISPOSITIVOS_VALIDOS:
        return None

    decodificado = decodificar_d1_driscoll(d1)

    fecha_trama = _fecha_trama_driscoll(dato)
    if fecha_trama is None:
        return None

    doc = {
        "imei": DRISCOLL_IMEI,
        "dispositivo": dispositivo,
        "fecha": fecha_trama,
        "fecha_trama": fecha_trama,
        "fecha_iso": fecha_trama.isoformat(),
        "received_at": dato.get("received_at"),
        "d1_raw": d1,
        "referencia_origen": {
            "coleccion": bd_gene(DRISCOLL_IMEI),
            "i": dato.get("i"),
            "fecha_cruda": fecha_trama,
            "fecha_iso": fecha_trama.isoformat(),
            "received_at": dato.get("received_at"),
        },
        **decodificado,
    }
    return doc


async def _guardar_en_general_driscoll(
    doc_ok: Dict[str, Any],
) -> str:
    """
    Upsert en GENERAL_{dispositivo} por clave (dispositivo, fecha).
    Evita duplicados si se reprocesa el mismo batch o se reejecuta el job.
    Retorna: 'insertado' | 'actualizado'.
    """
    dispositivo = doc_ok["dispositivo"]
    fecha = doc_ok["fecha"]
    destino = collection(bd_gene_driscoll_general(dispositivo))
    ahora = datetime.now()

    filtro = {"dispositivo": dispositivo, "fecha": fecha}
    existente = await destino.find_one(filtro, {"_id": 1})

    payload = {
        **doc_ok,
        "fecha": doc_ok["fecha_trama"],
        "fecha_iso": doc_ok["fecha_trama"].isoformat()
        if isinstance(doc_ok.get("fecha_trama"), datetime)
        else doc_ok.get("fecha_iso"),
        "actualizado_at": ahora,
    }
    if existente:
        await destino.update_one(filtro, {"$set": payload})
        await _actualizar_general_live(payload)
        return "actualizado"

    payload["creado_at"] = ahora
    await destino.insert_one(payload)
    await _actualizar_general_live(payload)
    return "insertado"


async def _actualizar_general_live(doc_ok: Dict[str, Any]) -> None:
    """
    Mantiene GENERAL_live con el último dato por dispositivo (AREA111, TUNEL111, …).
    Solo actualiza si la fecha de trama es más reciente que la almacenada.
    """
    dispositivo = doc_ok.get("dispositivo")
    fecha_nueva = doc_ok.get("fecha_trama") or doc_ok.get("fecha")
    if not dispositivo or not isinstance(fecha_nueva, datetime):
        return

    live_col = collection(DRISCOLL_LIVE_COLECCION)
    existente = await live_col.find_one(
        {"dispositivo": dispositivo},
        {"_id": 0, "fecha_trama": 1, "fecha": 1},
    )

    if existente:
        fecha_vieja = existente.get("fecha_trama") or existente.get("fecha")
        if isinstance(fecha_vieja, datetime) and fecha_nueva <= fecha_vieja:
            return

    payload = {
        k: v
        for k, v in {
            **doc_ok,
            "dispositivo": dispositivo,
            "fecha_trama": fecha_nueva,
            "fecha_iso": fecha_nueva.isoformat(),
            "actualizado_live_at": datetime.now(),
        }.items()
        if k != "_id"
    }
    await live_col.update_one(
        {"dispositivo": dispositivo},
        {"$set": payload},
        upsert=True,
    )


async def _ultimo_dato_general_driscoll(dispositivo: str) -> Optional[Dict[str, Any]]:
    """Último registro en GENERAL_{dispositivo} (fallback si live vacío)."""
    col = collection(bd_gene_driscoll_general(dispositivo))
    return await col.find_one(
        {"dispositivo": dispositivo},
        {"_id": 0},
        sort=[("fecha_trama", -1), ("fecha", -1)],
    )


async def consultar_driscoll_live(
    dispositivo: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Último estado por equipo desde GENERAL_live.
    Si un dispositivo no está en live, toma el más reciente de GENERAL_{dispositivo}.
    """
    live_col = collection(DRISCOLL_LIVE_COLECCION)

    if dispositivo:
        dispositivo = dispositivo.strip().upper()
        if dispositivo not in DRISCOLL_DISPOSITIVOS_VALIDOS:
            return {
                "valido": False,
                "dispositivo": dispositivo,
                "mensaje": f"Dispositivo no válido. Use: {sorted(DRISCOLL_DISPOSITIVOS_VALIDOS)}",
                "ultimo": None,
            }
        doc = await live_col.find_one({"dispositivo": dispositivo}, {"_id": 0})
        if not doc:
            doc = await _ultimo_dato_general_driscoll(dispositivo)
        return {
            "valido": True,
            "coleccion": DRISCOLL_LIVE_COLECCION,
            "dispositivo": dispositivo,
            "ultimo": _serializar_fila_driscoll(doc) if doc else None,
        }

    dispositivos: Dict[str, Any] = {}
    sin_dato: List[str] = []
    for nombre in sorted(DRISCOLL_DISPOSITIVOS_VALIDOS):
        doc = await live_col.find_one({"dispositivo": nombre}, {"_id": 0})
        if not doc:
            doc = await _ultimo_dato_general_driscoll(nombre)
        if doc:
            dispositivos[nombre] = _serializar_fila_driscoll(doc)
        else:
            sin_dato.append(nombre)

    return {
        "valido": True,
        "coleccion": DRISCOLL_LIVE_COLECCION,
        "total": len(dispositivos),
        "dispositivos": dispositivos,
        "sin_dato": sin_dato,
    }


async def _actualizar_referencia_proceso_driscoll(
    proceso_collection,
    proceso: Optional[Dict[str, Any]],
    fecha_hasta: Optional[datetime],
    resumen_batch: Dict[str, Any],
) -> None:
    """Persiste cursor hasta y resumen del último batch para continuar sin duplicar."""
    if fecha_hasta is None:
        return

    payload = {
        "imei": DRISCOLL_PROCESO_KEY,
        "tipo": "driscoll",
        "estado": 1,
        "hasta": fecha_hasta,
        "ultimo_proceso": datetime.now(),
        "ultimo_batch": resumen_batch,
        "coleccion_origen": bd_gene(DRISCOLL_IMEI),
    }

    if proceso:
        await proceso_collection.update_one(
            {"imei": DRISCOLL_PROCESO_KEY},
            {"$set": payload},
        )
    else:
        payload["fecha_inicio"] = datetime.now()
        await proceso_collection.insert_one(payload)


async def procesar_driscoll_tunel(limite: int = DRISCOLL_LIMITE_POR_EJECUCION) -> Dict[str, Any]:
    """
    Lee hasta `limite` tramas sin `driscoll_procesado_at` en colecciones TK del mes
    actual y anterior, decodifica d1 y upsert en GENERAL_{d4}.
    """
    proceso_collection = collection(bd_gene("proceso"))
    filtro = _filtro_pendientes_driscoll()
    colecciones_origen = _colecciones_driscoll_origen()

    proceso = await proceso_collection.find_one(
        {"imei": DRISCOLL_PROCESO_KEY, "estado": 1},
        {"_id": 0},
    )

    procesados = 0
    insertados = 0
    actualizados = 0
    omitidos = 0
    por_dispositivo: Dict[str, int] = {}
    por_coleccion_leida: Dict[str, int] = {}
    fecha_hasta = proceso.get("hasta") if proceso else None
    restante = limite

    for nombre_col in colecciones_origen:
        if restante <= 0:
            break

        base_collection = collection(nombre_col)
        leidos_en_col = 0

        async for dato in base_collection.find(filtro).sort("fecha", 1).limit(restante):
            fecha_hasta = dato.get("fecha") or fecha_hasta
            doc_id = dato["_id"]

            doc_sin_id = {k: v for k, v in dato.items() if k != "_id"}
            doc_ok = _construir_documento_driscoll(doc_sin_id)
            if doc_ok is None:
                omitidos += 1
                err = (
                    "fecha_invalida"
                    if _fecha_trama_driscoll(doc_sin_id) is None
                    else "d4_invalido"
                )
                await base_collection.update_one(
                    {"_id": doc_id},
                    {
                        "$set": {
                            "estado": 2,
                            "driscoll_error": err,
                            "driscoll_procesado_at": datetime.now(),
                        }
                    },
                )
                leidos_en_col += 1
                restante -= 1
                continue

            accion = await _guardar_en_general_driscoll(doc_ok)
            if accion == "insertado":
                insertados += 1
            else:
                actualizados += 1

            await base_collection.update_one(
                {"_id": doc_id},
                {
                    "$set": {
                        "estado": 2,
                        "driscoll_procesado_at": datetime.now(),
                    }
                },
            )

            dispositivo = doc_ok["dispositivo"]
            por_dispositivo[dispositivo] = por_dispositivo.get(dispositivo, 0) + 1
            procesados += 1
            leidos_en_col += 1
            restante -= 1

        if leidos_en_col:
            por_coleccion_leida[nombre_col] = leidos_en_col

    resumen_batch = {
        "procesados": procesados,
        "insertados": insertados,
        "actualizados": actualizados,
        "omitidos": omitidos,
        "por_dispositivo": por_dispositivo,
        "por_coleccion": por_coleccion_leida,
        "limite": limite,
    }

    if procesados > 0 or omitidos > 0:
        await _actualizar_referencia_proceso_driscoll(
            proceso_collection,
            proceso,
            fecha_hasta,
            resumen_batch,
        )

    pendientes_info = await _contar_pendientes_driscoll()

    return {
        "imei_origen": DRISCOLL_IMEI,
        "colecciones_origen": colecciones_origen,
        "coleccion_principal": bd_gene(DRISCOLL_IMEI),
        "procesados": procesados,
        "insertados": insertados,
        "actualizados": actualizados,
        "omitidos": omitidos,
        "por_dispositivo": por_dispositivo,
        "por_coleccion": por_coleccion_leida,
        "hasta": fecha_hasta.isoformat() if isinstance(fecha_hasta, datetime) else fecha_hasta,
        "referencia_proceso": {
            "imei": DRISCOLL_PROCESO_KEY,
            "coleccion": bd_gene("proceso"),
            "hasta": fecha_hasta.isoformat() if isinstance(fecha_hasta, datetime) else fecha_hasta,
            "pendientes_sin_driscoll": pendientes_info["total"],
            "pendientes_por_coleccion": pendientes_info["por_coleccion"],
        },
        "limite": limite,
    }


def _rango_fechas_driscoll(
    fecha_inicio: Optional[str],
    fecha_fin: Optional[str],
) -> tuple[datetime, datetime]:
    ahora = datetime.now()
    if not fecha_inicio or fecha_inicio == "0":
        inicio = ahora - timedelta(hours=12)
    else:
        inicio = convertir_fecha_inicio_ok(fecha_inicio)

    if not fecha_fin or fecha_fin == "0":
        fin = ahora
    else:
        fin = convertir_fecha_fin(fecha_fin)

    if fin < inicio:
        inicio, fin = fin, inicio
    return inicio, fin


async def consultar_driscoll_tunel(
    dispositivo: str,
    fecha_inicio: Optional[str] = None,
    fecha_fin: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Consulta colección GENERAL_{dispositivo} por rango de fechas.
    Sin fechas → últimas 12 horas.
    """
    dispositivo = (dispositivo or "").strip().upper()
    if dispositivo not in DRISCOLL_DISPOSITIVOS_VALIDOS:
        return {
            "dispositivo": dispositivo,
            "valido": False,
            "mensaje": f"Dispositivo no válido. Use: {sorted(DRISCOLL_DISPOSITIVOS_VALIDOS)}",
            "datos": [],
            "total": 0,
        }

    inicio, fin = _rango_fechas_driscoll(fecha_inicio, fecha_fin)
    destino = collection(bd_gene_driscoll_general(dispositivo))

    datos: List[Dict[str, Any]] = []
    async for row in destino.find(
        {"dispositivo": dispositivo, "fecha": {"$gte": inicio, "$lte": fin}},
        {"_id": 0},
    ).sort("fecha", 1):
        fila = dict(row)
        fecha_row = fila.get("fecha_trama") or fila.get("fecha")
        if isinstance(fecha_row, datetime):
            fila["fecha"] = fecha_row.isoformat()
            fila["fecha_trama"] = fecha_row.isoformat()
            fila["fecha_iso"] = fecha_row.isoformat()
        datos.append(_sanitizar_fila_driscoll(fila))

    grafica = _armar_grafica_driscoll(datos)

    return {
        "dispositivo": dispositivo,
        "coleccion": bd_gene_driscoll_general(dispositivo),
        "valido": True,
        "fecha_inicio": inicio.isoformat(),
        "fecha_fin": fin.isoformat(),
        "total": len(datos),
        "datos": datos,
        "grafica": grafica,
    }


# --- Proyecto DR / Túnel Planta (PROYECTO_DR) ---

PROYECTO_DR_IMEI = "PROYECTO_DR"
PROYECTO_DR_PROCESO_KEY = "PROYECTO_DR"

PROYECTO_DR_DISPOSITIVOS_VALIDOS = frozenset({
    "TUNEL111", "TUNEL222", "TUNEL333", "TUNEL444", "TUNEL555",
    "TUNEL666", "TUNEL777", "TUNEL888", "TUNEL999", "TUNELAAA",
    "AREA111", "AREA222", "LOADING",
    "PRETUNEL",
})

PROYECTO_DR_RANGOS_CAMPO: Dict[str, tuple[float, float]] = {
    "T_Suministro": (-40.0, 50.0),
    "T_Retorno": (-40.0, 50.0),
    "T_Evaporador": (-40.0, 50.0),
    "T_Condensador": (-20.0, 150.0),
    "T_Compresor": (-20.0, 150.0),
    "T_Ambiente": (-40.0, 50.0),
    "T_Usda1": (-20.0, 40.0),
    "T_Usda2": (-20.0, 40.0),
    "T_Usda3": (-20.0, 40.0),
    "T_Usda4": (-20.0, 40.0),
    "P_Humedad": (0.0, 99.0),
    "V_Voltaje": (0.0, 500.0),
    "T_Setpoint": (-40.0, 50.0),
    "T_PowerState": (0.0, 1.0),
}

PROYECTO_DR_LIMITE_POR_EJECUCION = 500
PROYECTO_DR_LIVE_COLECCION = "PROYECTO_DR_live"


def _valor_campo_proyecto_dr_valido(valor: Any, campo: str) -> Any:
    """
    Valida rangos sobre valores ya decodificados (post ÷10, excepto T_PowerState).
    Fuera de rango → null. Campos no listados → null.
    """
    rango = PROYECTO_DR_RANGOS_CAMPO.get(campo)
    if rango is None:
        return None
    if valor is None:
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    minimo, maximo = rango
    if numero < minimo or numero > maximo:
        return None
    if campo == "T_PowerState":
        return int(numero)
    return valor


def _sanitizar_fila_proyecto_dr(fila: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(fila)
    for campo in DRISCOLL_ETIQUETAS_D1:
        if campo in out:
            out[campo] = _valor_campo_proyecto_dr_valido(out[campo], campo)
    return out


def _serializar_fila_proyecto_dr(fila: Dict[str, Any]) -> Dict[str, Any]:
    if not fila:
        return fila
    out = _sanitizar_fila_proyecto_dr(dict(fila))
    for campo in ("fecha", "fecha_trama", "fecha_iso", "creado_at", "actualizado_at", "actualizado_live_at"):
        val = out.get(campo)
        if isinstance(val, datetime):
            out[campo] = val.isoformat()
    return out


def _armar_grafica_proyecto_dr(registros: List[Dict[str, Any]]) -> Dict[str, Any]:
    fechas: List[str] = []
    series: Dict[str, List[Any]] = {et: [] for et in DRISCOLL_ETIQUETAS_D1}

    for row in registros:
        f = row.get("fecha_iso") or row.get("fecha")
        if isinstance(f, datetime):
            fechas.append(f.isoformat())
        elif f is not None:
            fechas.append(str(f))
        else:
            fechas.append("")

        for etiqueta in DRISCOLL_ETIQUETAS_D1:
            series[etiqueta].append(_valor_campo_proyecto_dr_valido(row.get(etiqueta), etiqueta))

    return {
        "fechas": fechas,
        "series": series,
        "campos": list(DRISCOLL_ETIQUETAS_D1),
        "puntos": len(fechas),
    }


def _hex_a_entero_signado_16_proyecto_dr(valor: str) -> Optional[int]:
    """
    Convierte hex a entero con complemento a dos de 16 bits.
    Ej.: FFEB → 65515 (sin signo) → -21 (int16) → -2.1 tras ÷10.
    Valores < 0x8000 se mantienen positivos (B7 → 183).
    """
    unsigned = _parsear_hex_driscoll(valor)
    if unsigned is None:
        return None
    unsigned &= 0xFFFF
    if unsigned >= 0x8000:
        return unsigned - 0x10000
    return unsigned


def decodificar_d1_proyecto_dr(d1_csv: Optional[str]) -> Dict[str, Any]:
    """
    Pipeline PROYECTO_DR:
    hex → decimal con complemento a dos 16 bits (FFEB → -21) → ÷10 → validar rangos.
    T_PowerState sin signo ni ÷10. La validación de rangos es post-÷10.
    """
    resultado = _plantilla_driscoll_nula()

    if not d1_csv or not str(d1_csv).strip():
        return _sanitizar_fila_proyecto_dr(resultado)

    partes = [p.strip() if p is not None else "" for p in str(d1_csv).split(",")]
    if len(partes) < len(DRISCOLL_ETIQUETAS_D1):
        partes.extend([""] * (len(DRISCOLL_ETIQUETAS_D1) - len(partes)))
    elif len(partes) > len(DRISCOLL_ETIQUETAS_D1):
        partes = partes[: len(DRISCOLL_ETIQUETAS_D1)]

    for etiqueta, raw in zip(DRISCOLL_ETIQUETAS_D1, partes):
        if etiqueta == "T_PowerState":
            entero = _parsear_hex_driscoll(raw)
        else:
            entero = _hex_a_entero_signado_16_proyecto_dr(raw)

        if entero is None:
            resultado[etiqueta] = None
            continue
        if etiqueta == "T_PowerState":
            resultado[etiqueta] = entero
        else:
            resultado[etiqueta] = round(entero / 10.0, 1)

    return _sanitizar_fila_proyecto_dr(resultado)


def bd_gene_proyecto_dr(dispositivo: str) -> str:
    """Colección destino: DRISCOLL_TUNEL333, DRISCOLL_AREA111, etc."""
    return f"DRISCOLL_{dispositivo}"


def _d1_todos_cero(d1_csv: Optional[str]) -> bool:
    """Descarta lecturas erróneas donde todos los hex de d1 son 0 (antes de ÷10). No es validación de rango."""
    if not d1_csv or not str(d1_csv).strip():
        return True
    partes = [p.strip() if p is not None else "" for p in str(d1_csv).split(",")]
    if len(partes) < len(DRISCOLL_ETIQUETAS_D1):
        partes.extend([""] * (len(DRISCOLL_ETIQUETAS_D1) - len(partes)))
    for raw in partes[: len(DRISCOLL_ETIQUETAS_D1)]:
        entero = _parsear_hex_driscoll(raw)
        if entero is None or entero != 0:
            return False
    return True


def _colecciones_proyecto_dr_origen() -> List[str]:
    ahora = datetime.now()
    nombres: List[str] = []
    for offset in (0, 1):
        mes = ahora.month - offset
        anio = ahora.year
        if mes <= 0:
            mes += 12
            anio -= 1
        nombres.append(f"TK_{PROYECTO_DR_IMEI}_{mes:02d}_{anio}")
    return nombres


def _filtro_pendientes_proyecto_dr() -> Dict[str, Any]:
    return {
        "i": PROYECTO_DR_IMEI,
        "proyecto_dr_procesado_at": {"$exists": False},
    }


async def _contar_pendientes_proyecto_dr() -> Dict[str, Any]:
    filtro = _filtro_pendientes_proyecto_dr()
    por_coleccion: Dict[str, int] = {}
    total = 0
    for nombre in _colecciones_proyecto_dr_origen():
        n = await collection(nombre).count_documents(filtro)
        por_coleccion[nombre] = n
        total += n
    return {"total": total, "por_coleccion": por_coleccion}


def _construir_documento_proyecto_dr(dato: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    dispositivo = (dato.get("d4") or "").strip().upper()
    d1 = dato.get("d1")

    if dispositivo not in PROYECTO_DR_DISPOSITIVOS_VALIDOS:
        return None

    if _d1_todos_cero(d1):
        return None

    decodificado = decodificar_d1_proyecto_dr(d1)
    fecha_trama = _fecha_trama_driscoll(dato)
    if fecha_trama is None:
        return None

    return {
        "imei": PROYECTO_DR_IMEI,
        "dispositivo": dispositivo,
        "fecha": fecha_trama,
        "fecha_trama": fecha_trama,
        "fecha_iso": fecha_trama.isoformat(),
        "received_at": dato.get("received_at"),
        "d1_raw": d1,
        "referencia_origen": {
            "coleccion": bd_gene(PROYECTO_DR_IMEI),
            "i": dato.get("i"),
            "fecha_cruda": fecha_trama,
            "fecha_iso": fecha_trama.isoformat(),
            "received_at": dato.get("received_at"),
        },
        **decodificado,
    }


def _error_proyecto_dr(doc_sin_id: Dict[str, Any]) -> str:
    dispositivo = (doc_sin_id.get("d4") or "").strip().upper()
    if dispositivo not in PROYECTO_DR_DISPOSITIVOS_VALIDOS:
        return "d4_invalido"
    if _d1_todos_cero(doc_sin_id.get("d1")):
        return "lectura_todos_cero"
    if _fecha_trama_driscoll(doc_sin_id) is None:
        return "fecha_invalida"
    return "desconocido"


async def _guardar_en_driscoll_proyecto_dr(doc_ok: Dict[str, Any]) -> str:
    dispositivo = doc_ok["dispositivo"]
    fecha = doc_ok["fecha"]
    destino = collection(bd_gene_proyecto_dr(dispositivo))
    ahora = datetime.now()

    filtro = {"dispositivo": dispositivo, "fecha": fecha}
    existente = await destino.find_one(filtro, {"_id": 1})

    payload = {
        **doc_ok,
        "fecha": doc_ok["fecha_trama"],
        "fecha_iso": doc_ok["fecha_trama"].isoformat()
        if isinstance(doc_ok.get("fecha_trama"), datetime)
        else doc_ok.get("fecha_iso"),
        "actualizado_at": ahora,
    }

    live_doc = {k: v for k, v in payload.items() if k != "_id"}

    if existente:
        await destino.update_one(filtro, {"$set": payload})
        await _actualizar_proyecto_dr_live(live_doc)
        return "actualizado"

    payload["creado_at"] = ahora
    await destino.insert_one(payload)
    await _actualizar_proyecto_dr_live(live_doc)
    return "insertado"


async def _actualizar_proyecto_dr_live(doc_ok: Dict[str, Any]) -> None:
    dispositivo = doc_ok.get("dispositivo")
    fecha_nueva = doc_ok.get("fecha_trama") or doc_ok.get("fecha")
    if not dispositivo or not isinstance(fecha_nueva, datetime):
        return

    live_col = collection(PROYECTO_DR_LIVE_COLECCION)
    existente = await live_col.find_one(
        {"dispositivo": dispositivo},
        {"_id": 0, "fecha_trama": 1, "fecha": 1},
    )

    if existente:
        fecha_vieja = existente.get("fecha_trama") or existente.get("fecha")
        if isinstance(fecha_vieja, datetime) and fecha_nueva <= fecha_vieja:
            return

    payload = {
        k: v
        for k, v in {
            **doc_ok,
            "dispositivo": dispositivo,
            "fecha_trama": fecha_nueva,
            "fecha_iso": fecha_nueva.isoformat(),
            "actualizado_live_at": datetime.now(),
        }.items()
        if k != "_id"
    }
    await live_col.update_one(
        {"dispositivo": dispositivo},
        {"$set": payload},
        upsert=True,
    )


async def _ultimo_dato_proyecto_dr(dispositivo: str) -> Optional[Dict[str, Any]]:
    col = collection(bd_gene_proyecto_dr(dispositivo))
    return await col.find_one(
        {"dispositivo": dispositivo},
        {"_id": 0},
        sort=[("fecha_trama", -1), ("fecha", -1)],
    )


async def consultar_proyecto_dr_live(
    dispositivo: Optional[str] = None,
) -> Dict[str, Any]:
    live_col = collection(PROYECTO_DR_LIVE_COLECCION)

    if dispositivo:
        dispositivo = dispositivo.strip().upper()
        if dispositivo not in PROYECTO_DR_DISPOSITIVOS_VALIDOS:
            return {
                "valido": False,
                "dispositivo": dispositivo,
                "mensaje": f"Dispositivo no válido. Use: {sorted(PROYECTO_DR_DISPOSITIVOS_VALIDOS)}",
                "ultimo": None,
            }
        doc = await live_col.find_one({"dispositivo": dispositivo}, {"_id": 0})
        if not doc:
            doc = await _ultimo_dato_proyecto_dr(dispositivo)
        return {
            "valido": True,
            "coleccion": PROYECTO_DR_LIVE_COLECCION,
            "dispositivo": dispositivo,
            "ultimo": _serializar_fila_proyecto_dr(doc) if doc else None,
        }

    dispositivos: Dict[str, Any] = {}
    sin_dato: List[str] = []
    for nombre in sorted(PROYECTO_DR_DISPOSITIVOS_VALIDOS):
        doc = await live_col.find_one({"dispositivo": nombre}, {"_id": 0})
        if not doc:
            doc = await _ultimo_dato_proyecto_dr(nombre)
        if doc:
            dispositivos[nombre] = _serializar_fila_proyecto_dr(doc)
        else:
            sin_dato.append(nombre)

    return {
        "valido": True,
        "coleccion": PROYECTO_DR_LIVE_COLECCION,
        "total": len(dispositivos),
        "dispositivos": dispositivos,
        "sin_dato": sin_dato,
    }


async def _actualizar_referencia_proceso_proyecto_dr(
    proceso_collection,
    proceso: Optional[Dict[str, Any]],
    fecha_hasta: Optional[datetime],
    resumen_batch: Dict[str, Any],
) -> None:
    if fecha_hasta is None:
        return

    payload = {
        "imei": PROYECTO_DR_PROCESO_KEY,
        "tipo": "proyecto_dr",
        "estado": 1,
        "hasta": fecha_hasta,
        "ultimo_proceso": datetime.now(),
        "ultimo_batch": resumen_batch,
        "coleccion_origen": bd_gene(PROYECTO_DR_IMEI),
    }

    if proceso:
        await proceso_collection.update_one(
            {"imei": PROYECTO_DR_PROCESO_KEY},
            {"$set": payload},
        )
    else:
        payload["fecha_inicio"] = datetime.now()
        await proceso_collection.insert_one(payload)


async def procesar_proyecto_dr(
    limite: int = PROYECTO_DR_LIMITE_POR_EJECUCION,
) -> Dict[str, Any]:
    """
    Lee hasta `limite` tramas sin `proyecto_dr_procesado_at`, decodifica d1
    y upsert en DRISCOLL_{d4}. Descarta lecturas con todos los campos en 0.
    """
    proceso_collection = collection(bd_gene("proceso"))
    filtro = _filtro_pendientes_proyecto_dr()
    colecciones_origen = _colecciones_proyecto_dr_origen()

    proceso = await proceso_collection.find_one(
        {"imei": PROYECTO_DR_PROCESO_KEY, "estado": 1},
        {"_id": 0},
    )

    procesados = 0
    insertados = 0
    actualizados = 0
    omitidos = 0
    por_dispositivo: Dict[str, int] = {}
    por_coleccion_leida: Dict[str, int] = {}
    fecha_hasta = proceso.get("hasta") if proceso else None
    restante = limite

    for nombre_col in colecciones_origen:
        if restante <= 0:
            break

        base_collection = collection(nombre_col)
        leidos_en_col = 0

        async for dato in base_collection.find(filtro).sort("fecha", 1).limit(restante):
            fecha_hasta = dato.get("fecha") or fecha_hasta
            doc_id = dato["_id"]
            doc_sin_id = {k: v for k, v in dato.items() if k != "_id"}
            doc_ok = _construir_documento_proyecto_dr(doc_sin_id)

            if doc_ok is None:
                omitidos += 1
                await base_collection.update_one(
                    {"_id": doc_id},
                    {
                        "$set": {
                            "estado": 2,
                            "proyecto_dr_error": _error_proyecto_dr(doc_sin_id),
                            "proyecto_dr_procesado_at": datetime.now(),
                        }
                    },
                )
                leidos_en_col += 1
                restante -= 1
                continue

            accion = await _guardar_en_driscoll_proyecto_dr(doc_ok)
            if accion == "insertado":
                insertados += 1
            else:
                actualizados += 1

            await base_collection.update_one(
                {"_id": doc_id},
                {
                    "$set": {
                        "estado": 2,
                        "proyecto_dr_procesado_at": datetime.now(),
                    }
                },
            )

            dispositivo = doc_ok["dispositivo"]
            por_dispositivo[dispositivo] = por_dispositivo.get(dispositivo, 0) + 1
            procesados += 1
            leidos_en_col += 1
            restante -= 1

        if leidos_en_col:
            por_coleccion_leida[nombre_col] = leidos_en_col

    resumen_batch = {
        "procesados": procesados,
        "insertados": insertados,
        "actualizados": actualizados,
        "omitidos": omitidos,
        "por_dispositivo": por_dispositivo,
        "por_coleccion": por_coleccion_leida,
        "limite": limite,
    }

    if procesados > 0 or omitidos > 0:
        await _actualizar_referencia_proceso_proyecto_dr(
            proceso_collection,
            proceso,
            fecha_hasta,
            resumen_batch,
        )

    pendientes_info = await _contar_pendientes_proyecto_dr()

    return {
        "imei_origen": PROYECTO_DR_IMEI,
        "colecciones_origen": colecciones_origen,
        "coleccion_principal": bd_gene(PROYECTO_DR_IMEI),
        "procesados": procesados,
        "insertados": insertados,
        "actualizados": actualizados,
        "omitidos": omitidos,
        "por_dispositivo": por_dispositivo,
        "por_coleccion": por_coleccion_leida,
        "hasta": fecha_hasta.isoformat() if isinstance(fecha_hasta, datetime) else fecha_hasta,
        "referencia_proceso": {
            "imei": PROYECTO_DR_PROCESO_KEY,
            "coleccion": bd_gene("proceso"),
            "hasta": fecha_hasta.isoformat() if isinstance(fecha_hasta, datetime) else fecha_hasta,
            "pendientes_sin_procesar": pendientes_info["total"],
            "pendientes_por_coleccion": pendientes_info["por_coleccion"],
        },
        "limite": limite,
    }


async def consultar_proyecto_dr(
    dispositivo: str,
    fecha_inicio: Optional[str] = None,
    fecha_fin: Optional[str] = None,
) -> Dict[str, Any]:
    """Consulta DRISCOLL_{dispositivo}. Sin fechas → últimas 12 horas."""
    dispositivo = (dispositivo or "").strip().upper()
    if dispositivo not in PROYECTO_DR_DISPOSITIVOS_VALIDOS:
        return {
            "dispositivo": dispositivo,
            "valido": False,
            "mensaje": f"Dispositivo no válido. Use: {sorted(PROYECTO_DR_DISPOSITIVOS_VALIDOS)}",
            "datos": [],
            "total": 0,
        }

    inicio, fin = _rango_fechas_driscoll(fecha_inicio, fecha_fin)
    destino = collection(bd_gene_proyecto_dr(dispositivo))

    datos: List[Dict[str, Any]] = []
    async for row in destino.find(
        {"dispositivo": dispositivo, "fecha": {"$gte": inicio, "$lte": fin}},
        {"_id": 0},
    ).sort("fecha", 1):
        fila = dict(row)
        fecha_row = fila.get("fecha_trama") or fila.get("fecha")
        if isinstance(fecha_row, datetime):
            fila["fecha"] = fecha_row.isoformat()
            fila["fecha_trama"] = fecha_row.isoformat()
            fila["fecha_iso"] = fecha_row.isoformat()
        datos.append(_sanitizar_fila_proyecto_dr(fila))

    grafica = _armar_grafica_proyecto_dr(datos)

    return {
        "dispositivo": dispositivo,
        "coleccion": bd_gene_proyecto_dr(dispositivo),
        "valido": True,
        "fecha_inicio": inicio.isoformat(),
        "fecha_fin": fin.isoformat(),
        "total": len(datos),
        "datos": datos,
        "grafica": grafica,
    }







            
    
    
    
    
            











    
    
    
        
        
        


        






    
    
