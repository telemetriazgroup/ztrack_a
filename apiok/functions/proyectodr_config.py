"""Configuración global de la UI PROYECTO_DR (zona horaria de visualización y unidades)."""

from datetime import datetime
from typing import Any, Dict, Optional

from apiok.database import collection

CONFIG_MODULO = "proyectodr"
CONFIG_COLLECTION = collection("proyectodr_config")

DEFAULT_TZ_OFFSET = -7
DEFAULT_TEMP_UNIT = "F"
DEFAULT_LANG = "es"
API_DATA_TZ_OFFSET = -5  # Los datos en Mongo permanecen en GMT-5


def _config_por_defecto(es_default: bool = True) -> Dict[str, Any]:
    return {
        "modulo": CONFIG_MODULO,
        "tz_offset": DEFAULT_TZ_OFFSET,
        "temp_unit": DEFAULT_TEMP_UNIT,
        "lang": DEFAULT_LANG,
        "api_data_tz_offset": API_DATA_TZ_OFFSET,
        "device_tz_offset": None,
        "is_default": es_default,
    }


def _normalizar_tz_offset(valor: Any) -> int:
    try:
        offset = int(valor)
    except (TypeError, ValueError):
        return DEFAULT_TZ_OFFSET
    return max(-12, min(14, offset))


def _normalizar_temp_unit(valor: Any) -> str:
    return "C" if str(valor).upper() == "C" else "F"


def _normalizar_lang(valor: Any) -> str:
    return "en" if str(valor).lower() == "en" else "es"


def _serializar_config(doc: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not doc:
        return _config_por_defecto(True)
    device_tz = doc.get("device_tz_offset")
    return {
        "modulo": CONFIG_MODULO,
        "tz_offset": _normalizar_tz_offset(doc.get("tz_offset")),
        "temp_unit": _normalizar_temp_unit(doc.get("temp_unit")),
        "lang": _normalizar_lang(doc.get("lang")),
        "api_data_tz_offset": API_DATA_TZ_OFFSET,
        "device_tz_offset": _normalizar_tz_offset(device_tz) if device_tz is not None else None,
        "is_default": False,
        "updated_at": doc.get("updated_at"),
    }


async def obtener_config_proyectodr() -> Dict[str, Any]:
    """Lee la configuración guardada o devuelve los valores por defecto."""
    doc = await CONFIG_COLLECTION.find_one({"modulo": CONFIG_MODULO}, {"_id": 0})
    return _serializar_config(doc)


async def guardar_config_proyectodr(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Persiste zona horaria de visualización, unidad de temperatura e idioma."""
    ahora = datetime.now()
    set_doc = {
        "modulo": CONFIG_MODULO,
        "tz_offset": _normalizar_tz_offset(payload.get("tz_offset")),
        "temp_unit": _normalizar_temp_unit(payload.get("temp_unit")),
        "lang": _normalizar_lang(payload.get("lang")),
        "api_data_tz_offset": API_DATA_TZ_OFFSET,
        "updated_at": ahora,
    }
    if payload.get("device_tz_offset") is not None:
        set_doc["device_tz_offset"] = _normalizar_tz_offset(payload.get("device_tz_offset"))
    existente = await CONFIG_COLLECTION.find_one({"modulo": CONFIG_MODULO}, {"_id": 1})
    if existente:
        await CONFIG_COLLECTION.update_one({"modulo": CONFIG_MODULO}, {"$set": set_doc})
    else:
        set_doc["created_at"] = ahora
        await CONFIG_COLLECTION.insert_one(set_doc)
    return _serializar_config(set_doc)
