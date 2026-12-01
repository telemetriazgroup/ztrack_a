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

Campos_MaduradorV1 = [
    "iRspRip","iOptRip","iCtrlRip","SP_PPM", "iDlyRip", "iDrtRip", "PPM_Sensor"
]

Campos_MaduradorV2 = [
    "campo_1","campo_2","campo_3","campo_4","campo_5","campo_6","campo_7","campo_8"
]

#0.0,1,1,32516,1051,0,0,0
#0.0,1,1,32516,1051,0,0,0
from dataclasses import dataclass ,fields ,asdict
from typing import Optional

#"1 32516 1051 0 0 0 0.0"
Campos_MaduradorV3 = [
    "campo_7","campo_2","campo_3","campo_4","campo_5","campo_6","campo_1","campo_8"
]
@dataclass
class MaduradorV1:
    iRspRip: Optional[int] = None
    iOptRip: Optional[int] = None
    iCtrlRip: Optional[int] = None
    SP_PPM: Optional[int] = None
    iDlyRip: Optional[int] = None
    iDrtRip: Optional[int] = None
    PPM_Sensor: Optional[float] = None
def Procesar_Madurador_V1(Texto):
    madurador = MaduradorV1()
    valores = Texto.split()
    tipos = {f.name: f.type for f in fields(MaduradorV1)}
    for campo, valor in zip(Campos_MaduradorV1, valores):
        tipo = tipos[campo]
        if hasattr(tipo, "__args__"):
            tipo = tipo.__args__[0]
        setattr(madurador, campo, tipo(valor))
    return madurador

@dataclass
class MaduradorV2:
    campo_1: Optional[float] = None
    campo_2: Optional[int] = None
    campo_3: Optional[int] = None
    campo_4: Optional[int] = None
    campo_5: Optional[int] = None
    campo_6: Optional[int] = None
    campo_7: Optional[int] = None
    campo_8: Optional[int] = None

@dataclass
class MaduradorV3:
    campo_7: Optional[float] = None
    campo_2: Optional[int] = None
    campo_3: Optional[int] = None
    campo_4: Optional[int] = None
    campo_5: Optional[int] = None
    campo_6: Optional[int] = None
    campo_1: Optional[float] = None
    campo_8: Optional[int] = None

def convertir_valor(valor, tipo):
    if valor is None:
        return None

    valor = str(valor).strip()

    if valor == "":
        return None

    if tipo == int:
        try:
            return int(float(valor))
        except (ValueError, TypeError):
            return None

    if tipo == float:
        try:
            return float(valor)
        except (ValueError, TypeError):
            return None

    if tipo == str:
        return valor

    if tipo == bool:
        return valor.lower() in ("1", "true", "si", "yes")

    return valor


def Procesar_Madurador_V2(Texto):

    madurador = MaduradorV2()
    valores = Texto.split(",")
    tipos = {f.name: f.type for f in fields(MaduradorV2)}
    #si valores no tiene la misma cantidad de elemnetos que Campos_MaduradorV2, se completa con none los valores que faltan
    if len(valores) != len(Campos_MaduradorV2):
        valores = valores + [None] * (len(Campos_MaduradorV2) - len(valores))
    for campo, valor in zip(Campos_MaduradorV2, valores):
        tipo = tipos[campo]

        if hasattr(tipo, "__args__"):
            tipo = tipo.__args__[0]

        setattr(madurador, campo, convertir_valor(valor, tipo))

    return madurador


def Procesar_Madurador_V3(Texto):

    madurador = MaduradorV3()
    valores = Texto.split()
    tipos = {f.name: f.type for f in fields(MaduradorV3)}
    #si valores no tiene la misma cantidad de elemnetos que Campos_MaduradorV2, se completa con none los valores que faltan
    if len(valores) != len(Campos_MaduradorV3):
        valores = valores + [None] * (len(Campos_MaduradorV3) - len(valores))
    for campo, valor in zip(Campos_MaduradorV3, valores):
        tipo = tipos[campo]

        if hasattr(tipo, "__args__"):
            tipo = tipo.__args__[0]

        setattr(madurador, campo, convertir_valor(valor, tipo))

    return madurador

def proceso_general_unidos(data):
    total ={}
    for key, value in data.items():

        
        if key == "d02":
            if value :
                resultado_json = procesar_texto(value,palabras,total)
                total =resultado_json
        elif key == "d03":
            if value :
                resultado_json = procesar_texto(value,palabras,total)
                total =resultado_json
        elif key == "d04":
            if value :
                resultado_json = datos_de_madurador(value,total)
                total =resultado_json
        elif key == "d08":
            if value :
                resultado_json = procesar_texto(value,palabras,total)
                total =resultado_json
        elif key == "rs":
            if value :
                resultado_json = procesar_tunel(value,total)
                total =resultado_json
    # crear un dispositivo json 
    dispositivo_extra = {
        "T_suministro": total['temp_supply_1'],
        "T_retorno": total['return_air'],
        "T_evaporador": total['evaporation_coil'],
        "T_ambiente": total['ambient_air'],
        "T_condensador": total['condensation_coil'],
        "T_compresor": total['compress_coil_1'],
        "P_humedad": total['relative_humidity'],
        "V_corrienteP1": total['consumption_ph_1'],
        "V_corrienteP2": total['consumption_ph_2'],
        "V_corrienteP3": total['consumption_ph_3'],
        "V_voltaje": total['line_voltage'],
        "V_frecuencia": total['line_frequency'],
        "T_usda1": total['cargo_1_temp'],
        "T_usda2": total['cargo_2_temp'],
        "T_usda3": total['cargo_3_temp'],
        "T_usda4": total['cargo_4_temp'],
        "T_setpoint": total['set_point'],
        "S_power": total['power_state'],
        "Alarm1": 0,
        "Alarm2": 0,
        "Alarm3":0,
        "Alarm4": 0,
        "Alarm5": 0,
        "Alarm6": 0,
        "Alarm7": 0,
        "Alarm8": 0,
        "S_plant": 0,
    }
    conjunto_ok = {
        "unidad": data['d01'],
        "pregunta": data['i'],
        "datos": dispositivo_extra
    }
    #total['conjunto'] es una lista añadir el conjunto_ok a la lista
    total['conjunto'].append(conjunto_ok)

    print("total")
    print(total)
    total['imei']=data['i']
    total['ip']=data['ip']
    total['device']=data['d01']
    total['fecha']=data['fecha']
    return total


lista_etiquetas_unidas = ["T_Suministro", "T_Retorno", "T_Evaporador", "T_Ambiente", "T_Condensador", "T_Compresor","P_Humedad", "V_CorrienteP1", "V_CorrienteP2", "V_CorrienteP3", "V_Voltaje", "V_Frecuencia", "T_Usda1", "T_Usda2", "T_Usda3", "T_Usda4", "T_Setpoint", "S_Power", "Alarm1", "Alarm2", "Alarm3", "Alarm4", "Alarm5", "Alarm6", "Alarm7", "Alarm8", "S_Plant"]

def procesar_tunel(texto,valor_json={}):
    if texto is None:
        return valor_json
    if valor_json is None:
        valor_json = {}

    procesar = texto.split("&")
    conjunto =[]

    for elemento in procesar:
        if elemento.startswith("UNIT"):
            unidad = elemento.split("_")[0]
            pregunta = elemento.split("_")[1]
            datos = elemento.split(":")[1]
            datos = datos.split(",")
            # VER DATOS
            print("unidad")
            print(unidad)
            print("datos")
            print(datos)

            conjunto_ok = procesar_tunel_maquina(datos,conjunto)
            #agregar el unidad y la pregunta al conjunto
            #armar el json con los datos
            conjunto_ok = {
                "unidad": unidad,
                "pregunta": pregunta,
                "datos": conjunto_ok
            }

            
            conjunto.append(conjunto_ok)
    print("conjunto")
    print(conjunto)

    valor_json['conjunto'] = conjunto
    return valor_json

def procesar_tunel_maquina(datos,valor_json):
    print("proceso ok")
    if datos is None:
        return valor_json
    if valor_json is None:
        valor_json = {}
    #procesar los datos de la maquina
    #return valor_json
    #datos = [17.7,23.5,22.1,27.2,42.9,46.3,75,12.7,12.0,13.2,461,60,0.0,0.0,21.8,0.0,2.7,1,255,0,0,0,0,0,0,0,0]
    #valor_json = {"UNIT111": {"QUEST": "LOSU1722810", "T_Suministro": 17.7, "T_Retorno": 23.5, "T_Evaporador": 22.1, "T_Ambiente": 27.2, "T_Condensador": 42.9, "T_Compresor": 46.3, "P_Humedad": 75, "V_CorrienteP1": 12.7, "V_CorrienteP2": 12.0, "V_CorrienteP3": 13.2, "V_Voltaje": 461, "V_Frecuencia": 60, "T_Usda1": 0.0, "T_Usda2": 0.0, "T_Usda3": 21.8, "T_Usda4": 0.0, "T_Setpoint": 2.7, "S_Power": 255, "Alarm1": 0, "Alarm2": 0, "Alarm3": 0, "Alarm4": 0, "Alarm5": 0, "Alarm6": 0, "Alarm7": 0, "Alarm8": 0, "S_Plant": 0}}
    #procesar los datos de la maquina
    #llenar datos segun las etiquetas y agregar al json , sino hay dato agregar None
    #tener en cuenta la cantidad en lista_etiquetas_unidas y unir con los datos de la maquina , si hay mas datos no considerar , si hay menos datos completar con None
    #ejemplo si hay 10 datos y 11 etiquetas , se debe completar el dato de la etiqueta con none
    #ejemplo si hay 10 datos y 9 etiquetas , solo considerar las  9 datos 

    # ✅ Versión simplificada
    datos_json = {}
    for i, etiqueta in enumerate(lista_etiquetas_unidas):
        datos_json[etiqueta] = datos[i] if i < len(datos) else None






   
    
    print("valor_json")
    print(datos_json)
    return datos_json

 






    



    


def proceso_general_termo_king(data):
    total ={}
    for key, value in data.items():

        
        if key == "d02":
            if value :
                resultado_json = procesar_texto(value,palabras,total)
                total =resultado_json
        elif key == "d03":
            if value :
                resultado_json = procesar_texto(value,palabras,total)
                total =resultado_json
        elif key == "d04":
            if value :
                resultado_json = datos_de_madurador(value,total)
                total =resultado_json
        elif key == "d08":
            if value :
                resultado_json = procesar_texto(value,palabras,total)
                total =resultado_json

        #if key.startswith("d") and key[1:].isdigit():
            #print("jete")
            #if value :
                #resultado_json = procesar_texto(value,palabras,total)
                #total =resultado_json



    #aqui agregamos lo que falta 


    total['imei']=data.get('i')
    total['ip']=data.get('ip')
    total['device']=data.get('d01') or data.get('d4')
    total['fecha']=data.get('fecha')
    return total



_HEX_VALIDOS = set("0123456789ABCDEFabcdef")


def _solo_caracteres_hex(texto: str) -> str:
    return "".join(c for c in str(texto) if c in _HEX_VALIDOS)


def _es_hex(s: str) -> bool:
    if not s:
        return False
    try:
        int(s, 16)
        return True
    except ValueError:
        return False


def filtrar_trama_corrupta(trama):
    resultado = ""
    i = 0
    while i < len(trama):
        # 1. Identificamos el valor del byte actual.
        # Si el byte es menor a 0x10, tu código agregó un '0' manualmente.
        if trama[i] == '0':
            # Caso Byte bajo (00 a 0F): Se enviaron '0' + 'X' + 'X'
            # Ejemplo para 0x02: UART4_Write('0'), Print('2'), Print('2') -> "022"
            byte_val = trama[i:i+2] # Tomamos el "02"
            if not _es_hex(byte_val):
                i += 1
                continue
            resultado += byte_val
            i += 3 # Saltamos el "0", el primer "2" y el segundo "2"
        else:
            # Caso Byte alto (10 a FF): Se enviaron 'XX' + 'XX'
            # Ejemplo para 0x1B: Print('1B'), Print('1B') -> "1B1B"
            byte_val = trama[i:i+2] # Tomamos el "1B"
            if len(byte_val) < 2 or not _es_hex(byte_val):
                i += 1
                continue
            resultado += byte_val
            i += 4 # Saltamos los 4 caracteres ("1B1B")
            
    return resultado


def preparar_trama_tk(trama: str) -> str:
    """
    Normaliza tramas TK con basura UART/ASCII incrustada.
    Prioriza el bloque desde 1B02/82A70x y deja solo caracteres hex.
    """
    if not trama:
        return ""
    trama = str(trama).strip()
    upper = trama.upper()

    for marcador in (
        "1B0204000082A700",
        "1B0204000082A701",
        "1B0204000082A706",
        "82A700",
        "82A701",
        "82A706",
    ):
        pos = upper.find(marcador)
        if pos != -1:
            inicio = upper.rfind("1B02", 0, pos + 1)
            trama = trama[inicio if inicio != -1 else pos:]
            break

    if upper.startswith("1B1B"):
        filtrada = filtrar_trama_corrupta(trama)
        filtrada_hex = _solo_caracteres_hex(filtrada)
        if any(m in filtrada_hex.upper() for m in ("82A700", "82A701", "82A706")):
            return filtrada_hex

    return _solo_caracteres_hex(trama)

# Prueba con tu inicio de trama: 1B1B 02 20 44 00...
#trama_corrupta = "1B1B0220440000008282A7A7"
#print(f"Original: {filtrar_trama_corrupta(trama_corrupta)}")
# Salida esperada: 1B0204000082A7

def proceso_general_termo_king_tk(data):
    total ={}
    for key, value in data.items():

        
        if key == "d1":
            if value:
                value = preparar_trama_tk(value)
                if value:
                    resultado_json = procesar_texto(value, palabras, total)
                    total = resultado_json
        elif key == "d2":
            if value:
                value = preparar_trama_tk(value) or value
                resultado_json = procesar_texto(value, palabras, total)
                total = resultado_json
        elif key == "d3":
            if value:
                resultado_json = proceso_intermedio(value, total)
                total = resultado_json
        elif key == "d8":
            if value:
                value = preparar_trama_tk(value) or value
                resultado_json = procesar_texto(value, palabras, total)
                total = resultado_json


    total['imei']=data.get('i')
    total['ip']=data.get('ip')
    total['device']=data.get('d4') or data.get('d01')
    total['fecha']=data.get('fecha')
    return total

def proceso_intermedio(texto,valor_json={}):
    #1 32516 1051 0 0 0 0.0,1B0204000082A70601008200FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF87D91B
    if texto is None:
        return valor_json
    if valor_json is None:
        valor_json = {}
    print("json inicial intermedio")
    print(valor_json)
    #separar el texto por la coma y solo tomar parte[0] y parte[1]
    texto = texto.split(",")
    #texto = texto[0] + "," + texto[1]
    nuevos_datos=Procesar_Madurador_V3(texto[0])
    valor_json.update(asdict(nuevos_datos))
    print("---------json intermedio con madurador---------")
    print(valor_json)
    #print("--------")
    #print(valor_json)
    #si parte[1] es diferente de None procesar la parte[1]
    #contar elementos de texto
    if len(texto) > 1:
        parte_hex = preparar_trama_tk(texto[1]) or texto[1]
        nuevos_datos = procesar_texto(parte_hex, palabras, valor_json)
        valor_json = nuevos_datos
        print("---------json intermedio con texto alarma---------")
        print(valor_json)
        #print("nuevos_datos")
        #print(nuevos_datos)
        #valor_json.update(asdict(nuevos_datos))
    return valor_json

def datos_de_madurador_tk(texto,valor_json={}):
    if texto is None:
        return valor_json
    if valor_json is None:
        valor_json = {}
    
    #print("ENTRO A PROCESAR_TRAMA")    
    # ✅ CORRECCIÓN: Usar update() para acumular sin sobrescribir
    #nuevos_datos = dict(zip(etiquetas, divisores))
    nuevos_datos=Procesar_Madurador_V3(texto)
    valor_json.update(asdict(nuevos_datos))
    #print("--------")
    #print(valor_json)
    return valor_json




def _formato_madurador_d04(texto: str) -> str:
    """
    d04 puede llegar en varios formatos:
    - V3: '1 32516 1051 0 0 0 0.0' (espacios, 7 tokens)
    - V2: '0.0,1,1,32516,1051,0,0,0' (comas, 8 campos)
    - Intermedio: madurador + trama hex separados por coma
    """
    texto = str(texto).strip()
    if not texto:
        return "vacio"
    if "," in texto:
        partes = [p.strip() for p in texto.split(",") if p.strip()]
        if len(partes) > 1 and (
            partes[1].startswith("1B")
            or "82A700" in partes[1]
            or "82A701" in partes[1]
            or "82A706" in partes[1]
        ):
            return "intermedio"
        return "v2"
    tokens = texto.split()
    if len(tokens) >= 7 or texto.count(" ") >= 6:
        return "v3"
    return "v3"


def datos_de_madurador(texto, valor_json=None):
    if texto is None:
        return valor_json if valor_json is not None else {}
    if valor_json is None:
        valor_json = {}

    formato = _formato_madurador_d04(texto)
    if formato == "vacio":
        return valor_json
    if formato == "intermedio":
        return proceso_intermedio(texto, valor_json)
    if formato == "v3":
        nuevos_datos = Procesar_Madurador_V3(texto)
    else:
        nuevos_datos = Procesar_Madurador_V2(texto)

    valor_json.update(asdict(nuevos_datos))
    return valor_json


def procesar_texto(texto,palabras,data={}):
    data_json={}
    if texto :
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

estructura_termoking_etiquetas = [
    "temp_supply_1","temp_supply_2","return_air","evaporation_coil","condensation_coil","compress_coil_1","compress_coil_2",
    "ambient_air","cargo_1_temp","cargo_2_temp","cargo_3_temp","cargo_4_temp","relative_humidity","avl","suction_pressure",
    "discharge_pressure","line_voltage","line_frequency","consumption_ph_1","consumption_ph_2","consumption_ph_3","co2_reading",
    "o2_reading","evaporator_speed","condenser_speed","battery_voltage","power_kwh","power_trip_reading","power_trip_duration",
    "suction_temp","discharge_temp","supply_air_temp","return_air_temp","dl_battery_temp","dl_battery_charge","power_consumption",
    "power_consumption_avg","suction_pressure_2","suction_temp_2","alarm_present","set_point","capacity_load","power_state",
    "controlling_mode","humidity_control","humidity_set_point","fresh_air_ex_mode","fresh_air_ex_rate","fresh_air_ex_delay",
    "set_point_o2","set_point_co2","defrost_term_temp","defrost_interval","water_cooled_conde","usda_trip","evaporator_exp_valve",
    "suction_mod_valve","hot_gas_valve","economizer_valve","numero_alarma","alarma_01","alarma_02","alarma_03","alarma_04","alarma_05",
    "alarma_06","alarma_07","alarma_08","alarma_09","alarma_10","lecturas_erradas","ethylene","imei","ip","campo_1","campo_2","campo_3",
    "campo_4","campo_5","campo_6","campo_7","campo_8","fecha"
]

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
        "cargo_1_temp": validar_valor(json_validar,"cargo_1_temp",-35,130),
        "cargo_2_temp": validar_valor(json_validar,"cargo_2_temp",-35,130),
        "cargo_3_temp": validar_valor(json_validar,"cargo_3_temp",-35,130),
        "cargo_4_temp": validar_valor(json_validar,"cargo_4_temp",-35,130),
        "relative_humidity": validar_valor(json_validar,"relative_humidity",0,100),
        "avl": validar_valor(json_validar,"avl",0,250),
        "suction_pressure": validar_valor(json_validar,"suction_pressure",-100,100),
        "discharge_pressure": validar_valor(json_validar,"discharge_pressure",-100,100),
        "line_voltage": validar_valor(json_validar,"line_voltage",0,500),
        "line_frequency": validar_valor(json_validar,"line_frequency",0,100),
        "consumption_ph_1": validar_valor(json_validar,"consumption_ph_1",0,100),
        "consumption_ph_2": validar_valor(json_validar,"consumption_ph_2",0,100),
        "consumption_ph_3": validar_valor(json_validar,"consumption_ph_3",0,100),
        "co2_reading": validar_valor(json_validar,"co2_reading",0,22),
        "o2_reading": validar_valor(json_validar,"o2_reading",0,22),
        "evaporator_speed": validar_valor(json_validar,"evaporator_speed",0,130),
        "condenser_speed": validar_valor(json_validar,"condenser_speed",0,130),
        "battery_voltage": validar_valor(json_validar,"battery_voltage",0,24),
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
        "alarm_present": validar_valor(json_validar,"alarm_present",0,20),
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
        "lecturas_erradas" : detectar_errores(estructura_termoking_etiquetas,json_validar),
        "ethylene": validar_valor(json_validar,"ethylene",0,300),
        "imei": json_validar['imei'],
        "ip": json_validar['ip'],
        "device": json_validar['device'],
        "campo_1":validar_valor(json_validar,"campo_1",-2,500),
        "campo_2":validar_valor(json_validar,"campo_2",-2,350),
        "campo_3":validar_valor(json_validar,"campo_3",-2,350),
        "campo_4":validar_valor(json_validar,"campo_4",-2,350),
        "campo_5":validar_valor(json_validar,"campo_5",-2,350),
        "campo_6":validar_valor(json_validar,"campo_6",-2,350),
        "campo_7":validar_valor(json_validar,"campo_7",-2,350),
        "campo_8":validar_valor(json_validar,"campo_8",-2,350),
        #sino existe conjunto poner none

        #"device": json_validar['device'],
    
        #"iPowerDO_Compresor": json_validar['iPowerDO_Compresor'],
        #"iPowerDO_EvaporatorH": json_validar['iPowerDO_EvaporatorH'],
        #"iPowerDO_EvaporatorL": json_validar['iPowerDO_EvaporatorL'],
        #"iPowerDO_Condenser": json_validar['iPowerDO_Condenser'],
        #"ietileno": json_validar['ietileno'],
        #"UNIT": json_validar['UNIT'],

        "fecha": json_validar['fecha']

    }
    return json_ok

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
        #return NoneAjustar el informe en el sector de apagado para el suministro a -18 en un aprimera etapa de recuperacion y -25 recuperacion total de suministro 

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