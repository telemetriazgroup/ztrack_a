"""
Seguimiento de estado para `proceso_madurador` (Termo King TK) según `ejemplo_log.md`:
fresh_air_ex_mode (intervalos desde/hasta), alarmas, compress_coil_1 (normal/esfuerzo/crítico),
históricos de set points y power_state, y utilidades etileno.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union

from apiok.functions.historico_tk import _is_sensor_error, _parse_fecha

# ---------------------------------------------------------------------------
# Umbrales compress_coil_1 (°C) — `ejemplo_log.md`
# ---------------------------------------------------------------------------


def _estado_compress_coil_1(valor: float) -> str:
    if valor <= 95:
        return "normal"
    if valor <= 102:
        return "esfuerzo"
    return "critico"


def _default_fresh_air_block() -> dict:
    return {
        "modo_actual": None,
        "fecha_modo_actual": None,
        "ultimo_modo_0": {"desde": None, "hasta": None},
        "ultimo_modo_1": {"desde": None, "hasta": None},
        "ultimo_modo_2": {"desde": None, "hasta": None},
    }


def _norm_interval(slot: Any) -> dict:
    if isinstance(slot, dict) and "desde" in slot and "hasta" in slot:
        return {"desde": slot.get("desde"), "hasta": slot.get("hasta")}
    return {"desde": None, "hasta": None}


def seguimiento_fresh_air_ex_mode(
    trama: dict, trama_fecha: datetime, existing: dict
) -> dict:
    raw = trama.get("fresh_air_ex_mode")
    block = existing.get("fresh_air_ex_mode")
    if not isinstance(block, dict):
        block = _default_fresh_air_block()

    if raw is None or _is_sensor_error(raw):
        b = {**_default_fresh_air_block(), **block}
        b["fecha_modo_actual"] = trama_fecha
        return {"fresh_air_ex_mode": b}

    try:
        modo = int(raw)
    except (TypeError, ValueError):
        return {}

    if modo not in (0, 1, 2):
        return {}

    prev = block.get("modo_actual")
    b = {**_default_fresh_air_block(), **block}
    b["modo_actual"] = modo
    b["fecha_modo_actual"] = trama_fecha
    k = f"ultimo_modo_{modo}"
    slot = _norm_interval(b.get(k))
    if prev != modo:
        slot["desde"] = trama_fecha
        slot["hasta"] = trama_fecha
    else:
        if slot.get("desde") is None:
            slot["desde"] = trama_fecha
        slot["hasta"] = trama_fecha
    b[k] = slot
    return {"fresh_air_ex_mode": b}


def seguimiento_alarmas(
    trama: dict, trama_fecha: datetime, existing: dict
) -> dict:
    raw_n = trama.get("numero_alarma")
    if raw_n is None:
        return {}
    try:
        n = int(raw_n)
    except (TypeError, ValueError):
        return {}

    prev = existing.get("alarmas") or {}
    ultima: dict = dict(prev.get("ultima_alarmas") or {})
    if not isinstance(ultima, dict):
        ultima = {}
    if n == 0:
        return {
            "alarmas": {
                "numero_alarma": 0,
                "activas": [],
                "ultima_alarmas": ultima,
            }
        }

    activas: List[str] = []
    for i in range(1, n + 1):
        sl = f"alarma_{i:02d}"
        activas.append(sl)
        code = trama.get(sl)
        if code is None or _is_sensor_error(code):
            continue
        entry = ultima.get(sl)
        if not isinstance(entry, dict):
            entry = {}
        if entry.get("numero") == code and entry.get("desde") is not None:
            entry["hasta"] = trama_fecha
        else:
            entry = {"numero": code, "desde": trama_fecha, "hasta": trama_fecha}
        ultima[sl] = entry

    return {
        "alarmas": {
            "numero_alarma": n,
            "activas": activas,
            "ultima_alarmas": ultima,
        }
    }


def _merge_compress_block(
    bloque: dict, nuevo: str, valor: float, t: datetime, prev: Optional[str]
) -> None:
    bloque["estado"] = nuevo
    bloque["valor_actual"] = valor
    if prev is None or prev != nuevo:
        if nuevo == "normal":
            bloque["fecha_inicio_normal"] = t
        elif nuevo == "esfuerzo":
            bloque["fecha_inicio_esfuerzo"] = t
        else:
            bloque["fecha_inicio_critico"] = t
    if nuevo == "normal":
        bloque["fecha_ultimo_normal"] = t
    elif nuevo == "esfuerzo":
        bloque["fecha_ultimo_esfuerzo"] = t
    else:
        bloque["fecha_ultimo_critico"] = t


_COMPRESS_KEYS = (
    "estado",
    "valor_actual",
    "fecha_inicio_normal",
    "fecha_ultimo_normal",
    "fecha_inicio_critico",
    "fecha_ultimo_critico",
    "fecha_inicio_esfuerzo",
    "fecha_ultimo_esfuerzo",
)


def seguimiento_compress_coil_1(
    trama: dict, trama_fecha: datetime, existing: dict
) -> dict:
    raw = trama.get("compress_coil_1")
    if raw is None or _is_sensor_error(raw):
        return {}
    try:
        valor = float(raw)
    except (TypeError, ValueError):
        return {}

    nuevo = _estado_compress_coil_1(valor)
    prev_block = existing.get("compress_coil_1")
    if not isinstance(prev_block, dict):
        bloque = {k: None for k in _COMPRESS_KEYS}
        _merge_compress_block(bloque, nuevo, valor, trama_fecha, None)
        return {"compress_coil_1": bloque}

    prev = prev_block.get("estado")
    bloque = {k: prev_block.get(k) for k in _COMPRESS_KEYS}
    _merge_compress_block(bloque, nuevo, valor, trama_fecha, prev)
    return {"compress_coil_1": bloque}


def _append_historial_rango_mismo_valor(
    lista: Optional[List[dict]],
    nuevo: Union[int, float],
    t: datetime,
) -> List[dict]:
    out: List[dict] = list(lista) if isinstance(lista, list) else []
    if not out:
        return [{"valor": nuevo, "desde": t, "hasta": t}]
    last = out[-1]
    if not isinstance(last, dict):
        out.append({"valor": nuevo, "desde": t, "hasta": t})
        return out
    try:
        lv = last.get("valor")
        same = lv is not None and float(lv) == float(nuevo)
    except (TypeError, ValueError):
        same = lv == nuevo
    if same:
        last = {**last, "hasta": t}
        out[-1] = last
    else:
        out.append({"valor": nuevo, "desde": t, "hasta": t})
    return out


def seguimiento_historial_valor_numerico(
    trama: dict,
    trama_fecha: datetime,
    existing: dict,
    clave_trama: str,
    clave_doc: str,
) -> dict:
    val = trama.get(clave_trama)
    if val is None or _is_sensor_error(val):
        return {}
    try:
        num = float(val) if not isinstance(val, (int, float)) else float(val)
    except (TypeError, ValueError):
        return {}
    arr = _append_historial_rango_mismo_valor(existing.get(clave_doc), num, trama_fecha)
    return {clave_doc: arr}


def seguimiento_historial_power_state(
    trama: dict, trama_fecha: datetime, existing: dict
) -> dict:
    raw = trama.get("power_state")
    if raw is None or _is_sensor_error(raw):
        return {}
    try:
        st = int(raw)
    except (TypeError, ValueError):
        return {}
    if st not in (0, 1):
        return {}
    lista = list(existing.get("historial_power_state") or [])
    estado_txt = "encendido" if st == 1 else "apagado"
    if not lista:
        return {
            "historial_power_state": [
                {"valor": st, "estado": estado_txt, "desde": trama_fecha, "hasta": trama_fecha}
            ]
        }
    last = lista[-1]
    if (
        isinstance(last, dict)
        and last.get("valor") == st
    ):
        last = {**last, "hasta": trama_fecha}
        lista[-1] = last
    else:
        lista.append(
            {"valor": st, "estado": estado_txt, "desde": trama_fecha, "hasta": trama_fecha}
        )
    return {"historial_power_state": lista}


def seguimiento_power_fechas_y_ultimo(
    trama: dict, trama_fecha: datetime, existing: dict
) -> dict:
    """Mantiene ultimo_power_state y fechas de transición (compatible con `historico_tk`)."""
    raw = trama.get("power_state")
    if raw is None or _is_sensor_error(raw):
        return {}
    try:
        st = int(raw)
    except (TypeError, ValueError):
        return {}
    if st not in (0, 1):
        return {}
    updates: dict = {}
    prev = existing.get("ultimo_power_state")
    if prev is None:
        if st == 1:
            updates["ultima_fecha_encendido"] = trama_fecha
        else:
            updates["ultimo_fecha_apagado"] = trama_fecha
    elif prev != st:
        if st == 1:
            updates["ultima_fecha_encendido"] = trama_fecha
        else:
            updates["ultimo_fecha_apagado"] = trama_fecha
    updates["ultimo_power_state"] = st
    return updates


def build_seguimiento_madurador_updates(trama: dict, existing: dict) -> dict:
    t = _parse_fecha(trama.get("fecha")) or datetime.now(timezone.utc)
    updates: dict = {"fecha_procesada": t}
    u = seguimiento_fresh_air_ex_mode(trama, t, existing)
    updates.update(u)
    u = seguimiento_alarmas(trama, t, existing)
    updates.update(u)
    u = seguimiento_compress_coil_1(trama, t, existing)
    updates.update(u)
    u = seguimiento_historial_valor_numerico(trama, t, existing, "set_point", "historico_set_point")
    updates.update(u)
    u = seguimiento_historial_valor_numerico(
        trama, t, existing, "humidity_set_point", "historial_humidity_set_point"
    )
    updates.update(u)
    u = seguimiento_historial_valor_numerico(
        trama, t, existing, "set_point_co2", "historial_set_point_co2"
    )
    updates.update(u)
    u = seguimiento_historial_power_state(trama, t, existing)
    updates.update(u)
    u = seguimiento_power_fechas_y_ultimo(trama, t, existing)
    updates.update(u)
    return updates


def merge_proceso_estado(base: dict, updates: dict) -> None:
    for k, v in updates.items():
        base[k] = v


def aplicar_sp_etileno_y_historial(
    existing: dict, nuevo_valor: Union[int, float], t: datetime
) -> dict:
    """Actualiza `sp_etileno` y el historial por tramos (mismo criterio que set_point)."""
    arr = _append_historial_rango_mismo_valor(
        existing.get("historial_sp_etileno"), float(nuevo_valor), t
    )
    return {"sp_etileno": nuevo_valor, "historial_sp_etileno": arr}


async def actualizar_seguimiento(
    proceso_collection: Any,
    imei: str,
    resultado_json: dict,
    *,
    existing: Optional[dict] = None,
) -> dict:
    """
    Calcula el dict a aplicar con `$set` a partir de la trama (resultado_json) y el estado
    acumulado. Si `existing` es None, lee el documento en `proceso_collection`.
    """
    if existing is None:
        ex = await proceso_collection.find_one({"imei": imei}, {"_id": 0}) or {}
    else:
        ex = existing
    return build_seguimiento_madurador_updates(resultado_json, ex)
