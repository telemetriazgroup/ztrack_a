from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from apiok.database import collection

COLECCION_CONTROL_OK = "dispositivos_STARCOOL_OFICIAL_OK"
COLECCION_FLEET_LATEST_STARCOOL = "fleet_latest_starcool"
ID_INICIAL_STARCOOL = 250000
GMT5 = timezone(timedelta(hours=-5))


def _ahora_naive_gmt5() -> datetime:
    return datetime.now(GMT5).replace(tzinfo=None)


def _ahora_gmt5() -> datetime:
    return datetime.now(GMT5)


def _iso_gmt5(valor: Any) -> Optional[str]:
    if valor is None:
        return None
    if isinstance(valor, str):
        return valor
    if isinstance(valor, datetime):
        dt = valor.replace(tzinfo=GMT5) if valor.tzinfo is None else valor.astimezone(GMT5)
        return dt.isoformat()
    return str(valor)


def bd_gene_s(imei: str) -> str:
    """Colección mensual StarCool: S_{imei}_{MM}_{YYYY} (calendario GMT-5)."""
    fet = _ahora_naive_gmt5()
    part = fet.strftime("_%m_%Y")
    return f"S_{imei}{part}"


def bd_oficial_starcool(imei: str) -> str:
    anio = _ahora_naive_gmt5().year
    return f"{imei}_STARCOOL_OFICIAL_{anio}"


def _periodo_actual() -> Tuple[str, int, str]:
    ahora = _ahora_naive_gmt5()
    mes = ahora.strftime("%m")
    anio = ahora.year
    return mes, anio, f"{mes}_{anio}"


def _inicio_mes_gmt5(mes: int, anio: int) -> datetime:
    return datetime(anio, mes, 1, 0, 0, 0)


def _normalizar_fecha(valor: Any) -> datetime:
    if isinstance(valor, datetime):
        return valor.replace(tzinfo=None) if valor.tzinfo else valor
    if isinstance(valor, str):
        try:
            return datetime.fromisoformat(valor.replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            pass
    return _ahora_naive_gmt5()


def Get_Number_starcool_one(vector, index, Bytes):
    inicio = int(index * Bytes)
    fin = int((index + 1) * Bytes)
    trama_recortada = vector[inicio:fin]
    valor_decimal = int(trama_recortada, 16)
    return valor_decimal / 10


def Get_Number_starcool(vector, index, Bytes):
    length = len(vector)
    index = index - 1
    index = index * 2
    Bytes = Bytes * 2
    cnt_bytes = 0
    numero = 0
    for i in range(0, length):
        if i >= index:
            if cnt_bytes < Bytes:
                numero = numero << 4
                numero = numero | Caracter_Hex_starcool(vector[i])
                cnt_bytes = cnt_bytes + 1
    return numero


def Caracter_Hex_starcool(val):
    hex_map = {
        "0": 0x0, "1": 0x1, "2": 0x2, "3": 0x3, "4": 0x4,
        "5": 0x5, "6": 0x6, "7": 0x7, "8": 0x8, "9": 0x9,
        "a": 0xA, "A": 0xA, "b": 0xB, "B": 0xB, "c": 0xC, "C": 0xC,
        "d": 0xD, "D": 0xD, "e": 0xE, "E": 0xE, "f": 0xF, "F": 0xF,
    }
    return hex_map.get(val, 0)


def Valor_Convertido_starcool(valve):
    if valve <= 0xFF:
        valve = 0xC000 | valve
    aux = valve
    signo = 0
    aux = aux & 0xF000
    if aux == 0xF000:
        signo = 1
        valve = valve - 0xF000
    else:
        valve = valve - 0xC000
    valve = valve & 0xFFFF
    valve = valve >> 4
    if signo == 1:
        valve = 0x100 - valve
    valve = valve / 4.0
    if signo == 1:
        valve = -valve
    return valve


def resultados_starcool(cadena):
    set_point = Valor_Convertido_starcool(Get_Number_starcool(cadena, 1, 2))
    supply_1 = Valor_Convertido_starcool(Get_Number_starcool(cadena, 3, 2))
    retorno = Valor_Convertido_starcool(Get_Number_starcool(cadena, 5, 2))
    evap = Valor_Convertido_starcool(Get_Number_starcool(cadena, 7, 2))
    ambien = Valor_Convertido_starcool(Get_Number_starcool(cadena, 9, 2))
    supply_2 = Valor_Convertido_starcool(Get_Number_starcool(cadena, 11, 2))
    usda_1 = Valor_Convertido_starcool(Get_Number_starcool(cadena, 13, 2))
    usda_2 = Valor_Convertido_starcool(Get_Number_starcool(cadena, 15, 2))
    usda_3 = Valor_Convertido_starcool(Get_Number_starcool(cadena, 17, 2))
    cargo_4 = Valor_Convertido_starcool(Get_Number_starcool(cadena, 19, 2))
    sp_humidity = Get_Number_starcool_one(cadena, 20, 2)
    humidity = Get_Number_starcool_one(cadena, 21, 2)
    o2_set = Get_Number_starcool_one(cadena, 34, 2)
    o2_reading = Get_Number_starcool_one(cadena, 35, 2)
    co2_set = Get_Number_starcool_one(cadena, 36, 2)
    co2_reading = Get_Number_starcool_one(cadena, 37, 2)
    return [
        set_point, supply_1, retorno, evap, ambien, supply_2,
        o2_set, o2_reading, co2_set, co2_reading,
        usda_1, usda_2, usda_3, cargo_4, sp_humidity, humidity,
    ]


def _convertir_fecha_param(fecha_str: Optional[str], default: datetime) -> datetime:
    if not fecha_str or fecha_str == "0":
        return default
    try:
        return datetime.strptime(fecha_str, "%d-%m-%Y_%H-%M-%S")
    except ValueError:
        return default


def _imei_de_dispositivo(doc: dict) -> Optional[str]:
    imei = doc.get("imei") or doc.get("i")
    return str(imei).strip() if imei else None


def _es_dispositivo_starcool(doc: dict) -> bool:
    tipo = doc.get("tipo") or doc.get("tipo_dispositivo") or ""
    return str(tipo).lower() == "starcool"


async def _buscar_dispositivos_starcool_mes() -> Tuple[str, List[dict]]:
    """
    Consulta S_dispositivos_{MM}_{YYYY} vía collection() (misma BD que termoking)
    y devuelve (nombre_coleccion, lista_dispositivos activos Starcool).
    """
    nombre_coleccion = bd_gene_s("dispositivos")
    col_dispositivos = collection(nombre_coleccion)
    query = {"estado": 1}
    dispositivos: List[dict] = []
    async for doc in col_dispositivos.find(query, {"_id": 0}).sort("imei", 1):
        if doc.get("tipo") or doc.get("tipo_dispositivo"):
            if not _es_dispositivo_starcool(doc):
                continue
        imei = _imei_de_dispositivo(doc)
        if imei:
            dispositivos.append({**doc, "imei": imei})
    return nombre_coleccion, dispositivos


# Solo d00–d02 llevan tramas útiles; recorrer d03…d08 / d1…d4 encarece el $or de Mongo.
CAMPOS_TRAMA_STARCOOL = ("d00", "d01", "d02")
HEADER_TELEMETRIA_STARCOOL = "161693"
ESTADO_TRAMA_PROCESADA = 2
ESTADO_TRAMA_SIN_TELEMETRIA = 3


def _es_hex_valido(valor: str) -> bool:
    if not valor or len(valor) % 2 != 0:
        return False
    try:
        int(valor, 16)
    except ValueError:
        return False
    return True


def _es_trama_telemetria_starcool(valor: Any, header: str = HEADER_TELEMETRIA_STARCOOL) -> bool:
    if not valor:
        return False
    trama = str(valor).strip().upper()
    if len(trama) < 100 or not trama.startswith(header):
        return False
    return _es_hex_valido(trama)


def _documento_tiene_header_161693(notificacion: dict) -> bool:
    for campo in CAMPOS_TRAMA_STARCOOL:
        valor = notificacion.get(campo)
        if valor and str(valor).strip().upper().startswith(HEADER_TELEMETRIA_STARCOOL):
            return True
    return False


def _filtro_mongo_trama_161693() -> dict:
    return {
        "$or": [{campo: {"$regex": f"^{HEADER_TELEMETRIA_STARCOOL}", "$options": "i"}} for campo in CAMPOS_TRAMA_STARCOOL]
    }


def extraer_datos_starcool(notificacion: dict) -> Optional[str]:
    """
    Localiza la trama hex de telemetría (header 161693, pág. 10 estándar).
    Solo busca en d00, d01 y d02:
    - d01 = trama completa
    - d01 = STARCOOL… / METRO + d02 = trama
    - d00 / d02 = trama (según formato del equipo)
    """
    for campo in CAMPOS_TRAMA_STARCOOL:
        valor = notificacion.get(campo)
        if _es_trama_telemetria_starcool(valor):
            return str(valor).strip().upper()
    return None


def extraer_codigo_starcool(notificacion: dict) -> Optional[str]:
    for campo in ("d01", "d00"):
        valor = notificacion.get(campo)
        if not valor:
            continue
        texto = str(valor).strip()
        upper = texto.upper()
        if upper.startswith("STARCOOL") or upper == "METRO":
            return texto
    return None


def _campo_trama_seleccionado(notificacion: dict) -> Optional[str]:
    for campo in CAMPOS_TRAMA_STARCOOL:
        valor = notificacion.get(campo)
        if _es_trama_telemetria_starcool(valor):
            return campo
    return None


def _analizar_campo_d(campo: str, valor: Any) -> dict:
    if valor is None or str(valor).strip() == "":
        return {
            "campo": campo,
            "presente": False,
            "candidato_telemetria": False,
        }
    texto = str(valor).strip()
    upper = texto.upper()
    candidato = _es_trama_telemetria_starcool(valor)
    info = {
        "campo": campo,
        "presente": True,
        "longitud": len(texto),
        "prefijo": upper[:24],
        "header_161693": upper.startswith(HEADER_TELEMETRIA_STARCOOL),
        "metadata_starcool": upper.startswith("STARCOOL") or upper == "METRO",
        "hex_valido": _es_hex_valido(upper) if len(upper) >= 100 else None,
        "candidato_telemetria": candidato,
    }
    if not candidato and upper.startswith(HEADER_TELEMETRIA_STARCOOL):
        if len(upper) < 100:
            info["motivo_rechazo"] = "longitud_menor_100"
        elif not _es_hex_valido(upper):
            info["motivo_rechazo"] = "hex_invalido"
    return info


def _diagnosticar_notificacion(notificacion: dict) -> dict:
    campos = [_analizar_campo_d(c, notificacion.get(c)) for c in CAMPOS_TRAMA_STARCOOL]
    campo_trama = _campo_trama_seleccionado(notificacion)
    captura = extraer_datos_starcool(notificacion)
    return {
        "fecha": _iso_gmt5(_normalizar_fecha(notificacion.get("fecha"))),
        "estado_entrada": notificacion.get("estado"),
        "tiene_header_161693": _documento_tiene_header_161693(notificacion),
        "codigo_unidad": extraer_codigo_starcool(notificacion),
        "campo_trama_seleccionado": campo_trama,
        "trama_extraida": bool(captura),
        "trama_longitud": len(captura) if captura else 0,
        "trama_prefijo": captura[:32] if captura else None,
        "campos_d": [c for c in campos if c.get("presente")],
    }


def _serializar_query_debug(valor: Any) -> Any:
    if isinstance(valor, datetime):
        return valor.isoformat()
    if isinstance(valor, dict):
        return {k: _serializar_query_debug(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_serializar_query_debug(v) for v in valor]
    return valor


def _es_modo_debug(ztrack_data: dict) -> bool:
    debug = ztrack_data.get("debug")
    if debug is True:
        return True
    try:
        return int(debug or 0) == 1
    except (TypeError, ValueError):
        return False


def construir_objeto_starcool_oficial(
    row: List,
    registro_id: int,
    fecha: datetime,
    imei: str,
    codigo_unidad: Optional[str] = None,
) -> dict:
    return {
        "id": registro_id,
        "imei": imei,
        "codigo_unidad": codigo_unidad,
        "set_point": row[0],
        "temp_supply_1": row[1],
        "temp_supply_2": row[5],
        "return_air": row[2],
        "evaporation_coil": row[3],
        "condensation_coil": 0.00,
        "compress_coil_1": None,
        "compress_coil_2": 0.00,
        "ambient_air": row[4],
        "cargo_1_temp": row[10],
        "cargo_2_temp": row[11],
        "cargo_3_temp": row[12],
        "cargo_4_temp": row[13],
        "relative_humidity": row[15],
        "avl": 0.00,
        "suction_pressure": 0.00,
        "discharge_pressure": 0.00,
        "line_voltage": 0.00,
        "line_frequency": 0.00,
        "consumption_ph_1": 0.00,
        "consumption_ph_2": 0.00,
        "consumption_ph_3": 0.00,
        "co2_reading": row[9],
        "o2_reading": row[7],
        "evaporator_speed": 0.00,
        "condenser_speed": 0.00,
        "power_kwh": 0.00,
        "power_trip_reading": 0.00,
        "suction_temp": 0.00,
        "discharge_temp": 0.00,
        "supply_air_temp": 0.00,
        "return_air_temp": 0.00,
        "dl_battery_temp": 0.00,
        "dl_battery_charge": 0.00,
        "power_consumption": 0.00,
        "power_consumption_avg": 0.00,
        "alarm_present": 0.00,
        "capacity_load": 0.00,
        "power_state": 1,
        "controlling_mode": 1,
        "humidity_control": 0.00,
        "humidity_set_point": row[14],
        "fresh_air_ex_mode": 0.00,
        "fresh_air_ex_rate": 0.00,
        "fresh_air_ex_delay": 0.00,
        "set_point_o2": row[6],
        "set_point_co2": row[8],
        "defrost_term_temp": 0.00,
        "defrost_interval": 0.00,
        "water_cooled_conde": 0.00,
        "usda_trip": 0.00,
        "evaporator_exp_valve": 0.00,
        "suction_mod_valve": 0.00,
        "hot_gas_valve": 0.00,
        "economizer_valve": 0.00,
        "ethylene": 0.00,
        "stateProcess": 0.00,
        "stateInyection": 0.00,
        "timerOfProcess": 0.00,
        "battery_voltage": 0.00,
        "power_trip_duration": 0.00,
        "modelo": "STARCOOL",
        "latitud": 0.00,
        "longitud": 0.00,
        "created_at": fecha,
        "telemetria_id": None,
        "inyeccion_etileno": 0,
        "defrost_prueba": 0,
        "ripener_prueba": 0,
        "sp_ethyleno": 0.00,
        "inyeccion_hora": 0.00,
        "inyeccion_pwm": 0.00,
        "extra_1": 0,
        "extra_2": 0,
        "extra_3": 0,
        "extra_4": 0,
        "extra_5": 0,
    }


def _resumen_ultimo_dato(objeto: dict) -> dict:
    campos = (
        "id", "imei", "created_at", "set_point", "temp_supply_1", "return_air",
        "evaporation_coil", "ambient_air", "relative_humidity", "co2_reading",
        "o2_reading", "humidity_set_point",
    )
    return {k: objeto[k] for k in campos if k in objeto}


_CAMPOS_ULTIMO_ESTADO = [
    "temp_supply_1", "return_air", "evaporation_coil", "condensation_coil", "compress_coil_1",
    "co2_reading", "o2_reading", "cargo_1_temp", "cargo_2_temp", "cargo_3_temp", "cargo_4_temp",
    "power_kwh", "numero_alarma", "sp_ethyleno", "set_point_o2", "set_point_co2",
    "power_state", "capacity_load", "telemetria_id", "created_at", "longitud", "latitud", "set_point",
]


def _normalizar_ultimo_dato_snapshot(doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not isinstance(doc, dict):
        return None
    out = _serializar_documento_oficial(doc)
    if "numero_alarma" not in out and "alarm_present" in out:
        out["numero_alarma"] = out.get("alarm_present")
    if "created_at" not in out and out.get("fecha"):
        out["created_at"] = out.get("fecha")
    return out


def _snapshot_tiene_campos_completos(doc: Optional[Dict[str, Any]]) -> bool:
    if not isinstance(doc, dict):
        return False
    # Los snapshots viejos guardaban solo un resumen corto; los nuevos deben
    # traer un payload rico para que z_temp no tenga que consultar detalle.
    claves = set(doc.keys())
    requeridos = {
        "ambient_air",
        "relative_humidity",
        "battery_voltage",
        "line_voltage",
        "line_frequency",
        "humidity_control",
    }
    return len(claves) >= 30 or len(claves & requeridos) >= 3


def _filtrar_campos_elementales(doc: Dict[str, Any], *, full: bool = True) -> Dict[str, Any]:
    serializado = _normalizar_ultimo_dato_snapshot(doc) or {}
    if full:
        return serializado

    out: Dict[str, Any] = {}
    for k in _CAMPOS_ULTIMO_ESTADO:
        out[k] = serializado.get(k)
    return out


def _fecha_como_gmt5(fecha: Optional[datetime]) -> Optional[datetime]:
    if fecha is None:
        return None
    if fecha.tzinfo is not None:
        return fecha.astimezone(GMT5)
    return fecha.replace(tzinfo=GMT5)


def _calcular_estado_conexion(fecha_ultima: Optional[datetime]) -> str:
    fecha_gmt5 = _fecha_como_gmt5(_normalizar_fecha(fecha_ultima) if fecha_ultima else None)
    if fecha_gmt5 is None:
        return "offline"
    minutos = (_ahora_gmt5() - fecha_gmt5).total_seconds() / 60
    if minutos <= 30:
        return "online"
    if minutos <= 24 * 60:
        return "wait"
    return "offline"


def _cerca_set_point(val: Any, set_point_val: Any, margen: float = 5.0) -> bool:
    try:
        return abs(float(val) - float(set_point_val)) <= margen
    except (TypeError, ValueError):
        return False


def _calcular_en_defrost(
    set_point_val: Any,
    temp_supply_1_val: Any,
    return_air_val: Any,
    evaporation_coil_val: Any,
) -> Optional[bool]:
    try:
        evap = float(evaporation_coil_val)
    except (TypeError, ValueError):
        return None
    if evap < 12 or evap > 30:
        return False
    return _cerca_set_point(temp_supply_1_val, set_point_val) or _cerca_set_point(return_air_val, set_point_val)


def _calcular_en_rango(set_point_val: Any, return_air_val: Any) -> Optional[bool]:
    try:
        return abs(float(return_air_val) - float(set_point_val)) <= 5
    except (TypeError, ValueError):
        return None


def _serializar_documento_oficial(doc: dict) -> dict:
    from apiok.serialize import json_safe

    out = json_safe(doc)
    if not isinstance(out, dict):
        return {}
    if "numero_alarma" not in out and "alarm_present" in out:
        out["numero_alarma"] = out.get("alarm_present")
    return out


async def _ultimo_documento_oficial(imei: str) -> Optional[dict]:
    coll = collection(bd_oficial_starcool(imei))
    return await coll.find_one({}, {"_id": 0}, sort=[("created_at", -1)])


def _armar_item_dispositivo_lista(imei: str, ultimo: Optional[dict], *, full: bool = True) -> dict:
    fecha_ultima = _normalizar_fecha(ultimo.get("created_at")) if ultimo else None
    fecha_gmt5 = _fecha_como_gmt5(fecha_ultima)
    minutos_desde = None
    if fecha_gmt5 is not None:
        minutos_desde = round((_ahora_gmt5() - fecha_gmt5).total_seconds() / 60, 1)

    if ultimo:
        dato = _filtrar_campos_elementales(ultimo, full=full)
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
        if full:
            dato = {}
        else:
            dato = {k: None for k in _CAMPOS_ULTIMO_ESTADO}
        power_state_texto = None
        en_rango = None
        en_defrost = None

    return {
        "imei": imei,
        "estado_conexion": _calcular_estado_conexion(fecha_ultima),
        "ultima_actualizacion": fecha_ultima.isoformat() if fecha_ultima else None,
        "minutos_desde_ultimo_dato": minutos_desde,
        "power_state_texto": power_state_texto,
        "en_rango": en_rango,
        "en_defrost": en_defrost,
        "ultimo_dato": dato,
    }


def _construir_doc_fleet_latest(imei: str, ultimo: Optional[dict]) -> dict:
    item = _armar_item_dispositivo_lista(imei, ultimo, full=True)
    item["estado"] = 1
    item["actualizado"] = _iso_gmt5(_ahora_naive_gmt5())
    return item


async def _upsert_fleet_latest_starcool(imei: str, ultimo: Optional[dict]) -> None:
    if not imei or not ultimo:
        return
    col_latest = collection(COLECCION_FLEET_LATEST_STARCOOL)
    await col_latest.update_one(
        {"imei": imei},
        {"$set": _construir_doc_fleet_latest(imei, ultimo)},
        upsert=True,
    )


def _recalcular_conexion(fecha_ultima: Any) -> Tuple[str, Optional[float]]:
    """La foto guarda el estado de cuando llegó la trama. Al servir se mide otra vez."""
    fecha = None
    if isinstance(fecha_ultima, datetime):
        fecha = fecha_ultima.replace(tzinfo=None) if fecha_ultima.tzinfo else fecha_ultima
    elif isinstance(fecha_ultima, str) and fecha_ultima.strip():
        try:
            parsed = datetime.fromisoformat(fecha_ultima.replace("Z", "+00:00"))
            fecha = parsed.replace(tzinfo=None)
        except ValueError:
            fecha = None
    if fecha is None:
        return "offline", None
    minutos = round((_ahora_gmt5() - _fecha_como_gmt5(fecha)).total_seconds() / 60, 1)
    if minutos < 0:
        minutos = 0.0
    return _calcular_estado_conexion(fecha), minutos


def _adaptar_doc_fleet_latest_a_respuesta(doc: Dict[str, Any], *, full: bool) -> Dict[str, Any]:
    ultimo = _normalizar_ultimo_dato_snapshot(doc.get("ultimo_dato")) or {}
    fecha = doc.get("ultima_actualizacion") or ultimo.get("created_at") or ultimo.get("fecha")
    estado, minutos = _recalcular_conexion(fecha)
    return {
        "imei": doc.get("imei"),
        "estado_conexion": estado,
        "ultima_actualizacion": doc.get("ultima_actualizacion"),
        "minutos_desde_ultimo_dato": minutos,
        "power_state_texto": doc.get("power_state_texto"),
        "en_rango": doc.get("en_rango"),
        "en_defrost": doc.get("en_defrost"),
        "ultimo_dato": _filtrar_campos_elementales(ultimo, full=full) if ultimo else {},
    }


async def listar_dispositivos_starcool_oficial(view: str = "full") -> Dict[str, Any]:
    _, _, periodo = _periodo_actual()
    col_ok = collection(COLECCION_CONTROL_OK)
    col_latest = collection(COLECCION_FLEET_LATEST_STARCOOL)
    dispositivos_out: List[dict] = []
    full = str(view).lower() != "compact"

    latest_rows: List[dict] = []
    async for row in col_latest.find({"estado": 1}, {"_id": 0}).sort("imei", 1):
        latest_rows.append(row)

    usable = [
        r for r in latest_rows
        if _snapshot_tiene_campos_completos(r.get("ultimo_dato") or {})
    ]
    if usable and (not full or len(usable) >= max(1, int(len(latest_rows) * 0.5))):
        for row in latest_rows:
            ud = _normalizar_ultimo_dato_snapshot(row.get("ultimo_dato")) or {}
            if full and not _snapshot_tiene_campos_completos(ud):
                imei = str(row.get("imei") or "").strip()
                if not imei:
                    continue
                ultimo = await _ultimo_documento_oficial(imei)
                item = _armar_item_dispositivo_lista(imei, ultimo, full=full)
                if _snapshot_tiene_campos_completos(item.get("ultimo_dato") or {}):
                    await collection(COLECCION_FLEET_LATEST_STARCOOL).update_one(
                        {"imei": imei},
                        {"$set": {**item, "estado": 1, "actualizado": _iso_gmt5(_ahora_naive_gmt5())}},
                        upsert=True,
                    )
                dispositivos_out.append(item)
            else:
                dispositivos_out.append(_adaptar_doc_fleet_latest_a_respuesta(row, full=full))
    else:
        vistos = set()
        async for estado in col_ok.find({"estado": 1, "periodo": periodo}, {"_id": 0}).sort("imei", 1):
            imei = str(estado.get("imei") or "").strip()
            if not imei or imei in vistos:
                continue
            vistos.add(imei)

            ultimo = _normalizar_ultimo_dato_snapshot(estado.get("ultimo_dato"))
            if ultimo and estado.get("hasta") and not ultimo.get("created_at"):
                ultimo["created_at"] = _iso_gmt5(_normalizar_fecha(estado["hasta"]))

            # Para snapshots antiguos, solo ir a la colección oficial si realmente
            # hace falta completar campos o no existe snapshot persistido.
            if ultimo is None or (full and not _snapshot_tiene_campos_completos(ultimo)):
                ultimo = await _ultimo_documento_oficial(imei)
                if ultimo is None and estado.get("hasta"):
                    coll = collection(bd_oficial_starcool(imei))
                    ultimo = await coll.find_one({"created_at": estado["hasta"]}, {"_id": 0})

            item = _armar_item_dispositivo_lista(imei, ultimo, full=full)
            await collection(COLECCION_FLEET_LATEST_STARCOOL).update_one(
                {"imei": imei},
                {"$set": {**item, "estado": 1, "actualizado": _iso_gmt5(_ahora_naive_gmt5())}},
                upsert=True,
            )
            dispositivos_out.append(item)

    online = sum(1 for d in dispositivos_out if d["estado_conexion"] == "online")
    wait = sum(1 for d in dispositivos_out if d["estado_conexion"] == "wait")
    offline = sum(1 for d in dispositivos_out if d["estado_conexion"] == "offline")

    return {
        "resumen": {
            "total_dispositivos": len(dispositivos_out),
            "online": online,
            "wait": wait,
            "offline": offline,
            "en_defrost": sum(1 for d in dispositivos_out if d.get("en_defrost") is True),
            "power_on": sum(1 for d in dispositivos_out if d.get("power_state_texto") == "on"),
            "power_off": sum(1 for d in dispositivos_out if d.get("power_state_texto") == "off"),
            "zona_horaria": "GMT-5",
        },
        "dispositivos": dispositivos_out,
    }


def _parsear_fecha_consulta(valor: Optional[str], default: datetime) -> datetime:
    if not valor:
        return default
    for fmt in ("%Y-%m-%d_%H-%M-%S", "%d-%m-%Y_%H-%M-%S"):
        try:
            return datetime.strptime(valor, fmt)
        except ValueError:
            continue
    raise ValueError(f"Formato de fecha inválido: {valor}")


async def buscar_datos_oficiales_starcool(
    imei: str,
    fecha_inicial: Optional[str] = None,
    fecha_final: Optional[str] = None,
) -> Dict[str, Any]:
    ahora = _ahora_naive_gmt5()
    try:
        fin = _parsear_fecha_consulta(fecha_final, ahora) if fecha_final else ahora
        inicio = _parsear_fecha_consulta(fecha_inicial, fin - timedelta(hours=12)) if fecha_inicial else fin - timedelta(hours=12)
    except ValueError as exc:
        return {"error": str(exc)}

    coll = collection(bd_oficial_starcool(imei))
    filtro = {"created_at": {"$gte": inicio, "$lte": fin}}
    total_datos = await coll.count_documents(filtro)
    datos: List[dict] = []
    if total_datos > 0:
        async for doc in coll.find(filtro, {"_id": 0}).sort("created_at", -1):
            datos.append(_serializar_documento_oficial(doc))

    return {
        "imei": imei,
        "fecha_inicial": _iso_gmt5(inicio),
        "fecha_final": _iso_gmt5(fin),
        "total_datos": total_datos,
        "datos": datos,
    }


async def ultimo_dato_valido_starcool(imei: str) -> Optional[dict]:
    ultimo = await _ultimo_documento_oficial(imei)
    if not ultimo:
        return None
    return _serializar_documento_oficial(ultimo)


async def ultimos_datos_procesados_starcool(imei: str, limit: int = 10) -> List[dict]:
    if limit <= 0:
        limit = 10
    coll = collection(bd_oficial_starcool(imei))
    datos: List[dict] = []
    async for doc in coll.find({}, {"_id": 0}).sort("created_at", -1).limit(limit):
        datos.append(_serializar_documento_oficial(doc))
    return datos


async def _obtener_estado_ok(imei: str, periodo: str) -> Optional[dict]:
    col_ok = collection(COLECCION_CONTROL_OK)
    return await col_ok.find_one({"imei": imei, "periodo": periodo}, {"_id": 0})


def _armar_query_tramas_imei(
    imei: str,
    estado_ok: Optional[dict],
    mes: str,
    anio: int,
    start_date: Optional[str],
    end_date: Optional[str],
) -> dict:
    inicio_mes = _inicio_mes_gmt5(int(mes), anio)
    query: Dict[str, Any] = {"i": imei, "estado": 1}

    if start_date and start_date != "0":
        filtro_fecha: Dict[str, Any] = {
            "$gte": _convertir_fecha_param(start_date, inicio_mes),
        }
        if end_date and end_date != "0":
            filtro_fecha["$lte"] = _convertir_fecha_param(end_date, _ahora_naive_gmt5())
        query["fecha"] = filtro_fecha
        return query

    if end_date and end_date != "0":
        query["fecha"] = {
            "$lte": _convertir_fecha_param(end_date, _ahora_naive_gmt5()),
        }

    if estado_ok and estado_ok.get("hasta"):
        hasta_dt = _normalizar_fecha(estado_ok["hasta"])
        condiciones: List[dict] = [{"fecha": {"$gt": hasta_dt}}]
        # Recuperar tramas 161693 anteriores a hasta que quedaron pendientes (estado=1).
        condiciones.append({"fecha": {"$lte": hasta_dt}, **_filtro_mongo_trama_161693()})
        query["$or"] = condiciones
    elif not query.get("fecha"):
        query["fecha"] = {"$gte": inicio_mes}

    return query


async def _marcar_trama_cruda(
    collection_origen,
    notificacion: dict,
    estado: int,
) -> None:
    raw_id = notificacion.get("_id")
    if raw_id is not None:
        await collection_origen.update_one({"_id": raw_id}, {"$set": {"estado": estado}})


async def _procesar_un_imei(
    imei: str,
    mes: str,
    anio: int,
    periodo: str,
    limit: int,
    start_date: Optional[str],
    end_date: Optional[str],
    debug: bool = False,
) -> dict:
    col_ok = collection(COLECCION_CONTROL_OK)
    estado_ok = await _obtener_estado_ok(imei, periodo)
    inicio_mes = _inicio_mes_gmt5(int(mes), anio)

    origen = bd_gene_s(imei)
    destino = bd_oficial_starcool(imei)
    collection_origen = collection(origen)
    collection_destino = collection(destino)
    query = _armar_query_tramas_imei(imei, estado_ok, mes, anio, start_date, end_date)

    registro_id = int(estado_ok.get("ultimo_id", ID_INICIAL_STARCOOL)) if estado_ok else ID_INICIAL_STARCOOL
    fecha_inicio_proceso = (
        _normalizar_fecha(estado_ok["fecha_inicio_proceso"])
        if estado_ok and estado_ok.get("fecha_inicio_proceso")
        else inicio_mes
    )

    procesados: List[dict] = []
    fallidos = 0
    ultima_fecha = estado_ok.get("hasta") if estado_ok else None
    ultimo_objeto = estado_ok.get("ultimo_dato") if estado_ok else None
    tramas_debug: List[dict] = []
    metricas_debug: Dict[str, int] = {
        "tramas_evaluadas": 0,
        "pendientes_query_total": 0,
        "procesado_ok": 0,
        "duplicado_sincronizado": 0,
        "sin_telemetria_marcado_3": 0,
        "extraccion_fallida_con_header": 0,
        "decode_error": 0,
    }

    if debug:
        metricas_debug["pendientes_query_total"] = await collection_origen.count_documents(query)

    cursor = collection_origen.find(query).sort("fecha", 1).limit(limit)
    async for notificacion in cursor:
        metricas_debug["tramas_evaluadas"] += 1
        diag = _diagnosticar_notificacion(notificacion) if debug else None
        captura = extraer_datos_starcool(notificacion)
        if not captura:
            fallidos += 1
            if _documento_tiene_header_161693(notificacion):
                metricas_debug["extraccion_fallida_con_header"] += 1
                accion = "pendiente_estado_1"
                decision = "extraccion_fallida"
                motivo = "Tiene header 161693 pero no pasó validación hex/longitud"
            else:
                await _marcar_trama_cruda(collection_origen, notificacion, ESTADO_TRAMA_SIN_TELEMETRIA)
                metricas_debug["sin_telemetria_marcado_3"] += 1
                accion = f"estado={ESTADO_TRAMA_SIN_TELEMETRIA}"
                decision = "sin_telemetria"
                motivo = "Sin trama 161693 en d00/d01/d02; marcada como ruido"
            if debug:
                tramas_debug.append({
                    **diag,
                    "decision": decision,
                    "motivo": motivo,
                    "accion_bd": accion,
                })
            continue
        try:
            row = resultados_starcool(captura[6:])
            fecha = _normalizar_fecha(notificacion.get("fecha"))
            existente = await collection_destino.find_one(
                {"imei": imei, "created_at": fecha},
                {"_id": 1},
            )
            if existente:
                await _marcar_trama_cruda(collection_origen, notificacion, ESTADO_TRAMA_PROCESADA)
                metricas_debug["duplicado_sincronizado"] += 1
                if debug:
                    tramas_debug.append({
                        **diag,
                        "decision": "duplicado_sincronizado",
                        "motivo": "Ya existe en colección oficial (mismo created_at)",
                        "accion_bd": f"estado={ESTADO_TRAMA_PROCESADA}",
                        "set_point": row[0],
                        "temp_supply_1": row[1],
                        "return_air": row[2],
                    })
                continue
            registro_id += 1
            codigo_unidad = extraer_codigo_starcool(notificacion)
            objeto = construir_objeto_starcool_oficial(
                row, registro_id, fecha, imei, codigo_unidad=codigo_unidad
            )
            await collection_destino.insert_one(objeto)
            await _marcar_trama_cruda(collection_origen, notificacion, ESTADO_TRAMA_PROCESADA)
            ultima_fecha = fecha
            ultimo_objeto = _serializar_documento_oficial(objeto)
            procesados.append({"id": registro_id, "fecha": fecha})
            metricas_debug["procesado_ok"] += 1
            if debug:
                tramas_debug.append({
                    **diag,
                    "decision": "procesado_ok",
                    "motivo": "Trama decodificada e insertada en oficial",
                    "accion_bd": f"insert + estado={ESTADO_TRAMA_PROCESADA}",
                    "registro_id": registro_id,
                    "set_point": row[0],
                    "temp_supply_1": row[1],
                    "return_air": row[2],
                    "ambient_air": row[4],
                })
        except Exception as exc:
            fallidos += 1
            metricas_debug["decode_error"] += 1
            print(f"Error procesando trama StarCool {imei}: {exc}")
            if debug:
                tramas_debug.append({
                    **diag,
                    "decision": "decode_error",
                    "motivo": str(exc),
                    "accion_bd": "ninguna",
                })

    procesados_en_ronda = len(procesados)
    if procesados_en_ronda > 0 and ultima_fecha is not None:
        doc_ok = {
            "imei": imei,
            "periodo": periodo,
            "mes": mes,
            "anio": anio,
            "fecha_inicio_proceso": fecha_inicio_proceso,
            "hasta": ultima_fecha,
            "ultimo_id": registro_id,
            "ultimo_dato": ultimo_objeto,
            "procesados_acumulado": int(estado_ok.get("procesados_acumulado", 0) if estado_ok else 0)
            + procesados_en_ronda,
            "actualizado": _ahora_naive_gmt5(),
            "estado": 1,
        }
        await col_ok.update_one(
            {"imei": imei, "periodo": periodo},
            {"$set": doc_ok},
            upsert=True,
        )
        await _upsert_fleet_latest_starcool(imei, ultimo_objeto)
    elif not estado_ok:
        await col_ok.update_one(
            {"imei": imei, "periodo": periodo},
            {
                "$setOnInsert": {
                    "imei": imei,
                    "periodo": periodo,
                    "mes": mes,
                    "anio": anio,
                    "fecha_inicio_proceso": inicio_mes,
                    "hasta": None,
                    "ultimo_id": ID_INICIAL_STARCOOL,
                    "ultimo_dato": None,
                    "procesados_acumulado": 0,
                    "actualizado": _ahora_naive_gmt5(),
                    "estado": 1,
                }
            },
            upsert=True,
        )

    resultado: Dict[str, Any] = {
        "imei": imei,
        "coleccion_origen": origen,
        "coleccion_destino": destino,
        "fecha_inicio_proceso": fecha_inicio_proceso,
        "hasta": ultima_fecha,
        "ultimo_dato": ultimo_objeto,
        "procesados": procesados_en_ronda,
        "fallidos": fallidos,
        "registros": procesados,
    }
    if debug:
        resultado["query"] = _serializar_query_debug(query)
        resultado["metricas_debug"] = metricas_debug
        resultado["tramas_debug"] = tramas_debug
        if metricas_debug["tramas_evaluadas"] == 0:
            resultado["motivo_sin_tramas"] = (
                "La query no devolvió documentos con estado=1 en el rango configurado"
            )
    else:
        resultado["query"] = _serializar_query_debug(query)
    return resultado


async def Procesar_Trama_Starcool(ztrack_data: dict) -> dict:
    """
    Ronda batch StarCool (mismo patrón de BD que termoking.py):
    - collection(bd_gene_s("dispositivos")) → S_dispositivos_{MM}_{YYYY}
    - collection(bd_gene_s(imei))         → S_{imei}_{MM}_{YYYY}
    - collection(bd_oficial_starcool(imei)) → {imei}_STARCOOL_OFICIAL_{año}
    - collection(dispositivos_STARCOOL_OFICIAL_OK) → control incremental
    """
    mes, anio, periodo = _periodo_actual()
    limit = int(ztrack_data.get("limit") or 100)
    if limit <= 0:
        limit = 100

    start_date = ztrack_data.get("start_date") or "0"
    end_date = ztrack_data.get("end_date") or "0"
    debug = _es_modo_debug(ztrack_data)

    coleccion_dispositivos, dispositivos = await _buscar_dispositivos_starcool_mes()

    if not dispositivos:
        return {
            "code": 404,
            "message": f"Sin dispositivos Starcool activos en {coleccion_dispositivos}",
            "periodo": periodo,
            "total_procesados": 0,
        }

    detalle: List[dict] = []
    total_procesados = 0
    total_fallidos = 0

    for dispositivo in dispositivos:
        imei = str(dispositivo["imei"])
        resultado = await _procesar_un_imei(
            imei, mes, anio, periodo, limit, start_date, end_date, debug=debug
        )
        detalle.append(resultado)
        total_procesados += resultado["procesados"]
        total_fallidos += resultado["fallidos"]

    respuesta: Dict[str, Any] = {
        "periodo": periodo,
        "mes": mes,
        "anio": anio,
        "coleccion_dispositivos": coleccion_dispositivos,
        "coleccion_control": COLECCION_CONTROL_OK,
        "coleccion_fleet_latest": COLECCION_FLEET_LATEST_STARCOOL,
        "dispositivos_encontrados": len(dispositivos),
        "dispositivos_atendidos": len(detalle),
        "limit_por_dispositivo": limit,
        "total_procesados": total_procesados,
        "total_fallidos": total_fallidos,
        "detalle": detalle,
    }
    if debug:
        respuesta["debug"] = True
        respuesta["metricas_globales"] = {
            "procesado_ok": sum(d.get("metricas_debug", {}).get("procesado_ok", 0) for d in detalle),
            "duplicado_sincronizado": sum(
                d.get("metricas_debug", {}).get("duplicado_sincronizado", 0) for d in detalle
            ),
            "sin_telemetria_marcado_3": sum(
                d.get("metricas_debug", {}).get("sin_telemetria_marcado_3", 0) for d in detalle
            ),
            "extraccion_fallida_con_header": sum(
                d.get("metricas_debug", {}).get("extraccion_fallida_con_header", 0) for d in detalle
            ),
            "decode_error": sum(d.get("metricas_debug", {}).get("decode_error", 0) for d in detalle),
            "pendientes_query_total": sum(
                d.get("metricas_debug", {}).get("pendientes_query_total", 0) for d in detalle
            ),
        }
    return respuesta
