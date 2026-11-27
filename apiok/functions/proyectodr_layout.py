"""Layout del plano de planta PROYECTO_DR (posición visual ↔ equipo reefer)."""

import base64
import binascii
from datetime import datetime
from typing import Any, Dict, List, Optional

from apiok.database import collection

MAX_PLAN_IMAGE_BYTES = 2_500_000

LAYOUT_MODULO = "proyectodr_layout"
LAYOUT_COLLECTION = collection("proyectodr_config")

DISPOSITIVOS_PLANTA = [
    "PRETUNEL",
    "TUNEL111", "TUNEL222", "TUNEL333", "TUNEL444", "TUNEL555",
    "TUNEL666", "TUNEL777", "TUNEL888", "TUNEL999", "TUNELAAA",
    "AREA111", "AREA222", "LOADING",
]

DEFAULT_ZONE_LABELS: Dict[str, str] = {
    "pretunel": "Pre-túnel",
    "tunnel": "Blast Chiller · Túneles",
    "area": "Área de proceso · Ambiente único",
    "loading": "Loading · Despacho",
}

DEFAULT_PLAN_PROPORTIONS: Dict[str, float] = {
    "pretunel_col": 1.45,
    "tunnel_col": 1.0,
    "right_col": 0.9,
    "pretunel_min_px": 160,
}

SLOT_ZONE_MAP: Dict[str, str] = {
    "pretunel": "pretunel",
    "t-top-1": "tunnel",
    "t-top-2": "tunnel",
    "t-top-3": "tunnel",
    "t-top-4": "tunnel",
    "t-top-5": "tunnel",
    "t-bot-1": "tunnel",
    "t-bot-2": "tunnel",
    "t-bot-3": "tunnel",
    "t-bot-4": "tunnel",
    "t-bot-5": "tunnel",
    "area-top": "area",
    "area-bot": "area",
    "loading": "loading",
}

DEFAULT_SLOTS: List[Dict[str, Any]] = [
    {"id": "pretunel", "area": "pretunel", "label": "PRETUNEL", "zone": "pretunel"},
    {"id": "t-top-1", "area": "t-top-1", "label": "Túnel N", "zone": "tunnel"},
    {"id": "t-top-2", "area": "t-top-2", "label": "Túnel N", "zone": "tunnel"},
    {"id": "t-top-3", "area": "t-top-3", "label": "Túnel N", "zone": "tunnel"},
    {"id": "t-top-4", "area": "t-top-4", "label": "Túnel N", "zone": "tunnel"},
    {"id": "t-top-5", "area": "t-top-5", "label": "Túnel N", "zone": "tunnel"},
    {"id": "area-top", "area": "area-top", "label": "Processing", "zone": "area"},
    {"id": "tunnel-band", "area": "tunnel-band", "label": "BLAST CHILLER", "zone": "label", "readonly": True},
    {"id": "t-bot-1", "area": "t-bot-1", "label": "Túnel S", "zone": "tunnel"},
    {"id": "t-bot-2", "area": "t-bot-2", "label": "Túnel S", "zone": "tunnel"},
    {"id": "t-bot-3", "area": "t-bot-3", "label": "Túnel S", "zone": "tunnel"},
    {"id": "t-bot-4", "area": "t-bot-4", "label": "Túnel S", "zone": "tunnel"},
    {"id": "t-bot-5", "area": "t-bot-5", "label": "Túnel S", "zone": "tunnel"},
    {"id": "area-bot", "area": "area-bot", "label": "Processing", "zone": "area"},
    {"id": "loading", "area": "loading", "label": "Loading / Despacho", "zone": "loading"},
]

DEFAULT_ASSIGNMENTS: Dict[str, str] = {
    "pretunel": "PRETUNEL",
    "t-top-1": "TUNEL111",
    "t-top-2": "TUNEL222",
    "t-top-3": "TUNEL333",
    "t-top-4": "TUNEL444",
    "t-top-5": "TUNEL555",
    "t-bot-1": "TUNEL666",
    "t-bot-2": "TUNEL777",
    "t-bot-3": "TUNEL888",
    "t-bot-4": "TUNEL999",
    "t-bot-5": "TUNELAAA",
    "area-top": "AREA111",
    "area-bot": "AREA222",
    "loading": "LOADING",
}


def _layout_por_defecto(es_default: bool = True) -> Dict[str, Any]:
    return {
        "modulo": LAYOUT_MODULO,
        "slots": DEFAULT_SLOTS,
        "assignments": dict(DEFAULT_ASSIGNMENTS),
        "zone_labels": dict(DEFAULT_ZONE_LABELS),
        "plan_proportions": dict(DEFAULT_PLAN_PROPORTIONS),
        "slot_zone_map": SLOT_ZONE_MAP,
        "dispositivos": DISPOSITIVOS_PLANTA,
        "is_default": es_default,
        "has_plan_image": False,
    }


def _normalizar_assignments(raw: Any) -> Dict[str, str]:
    if not isinstance(raw, dict):
        return dict(DEFAULT_ASSIGNMENTS)
    out: Dict[str, str] = {}
    valid_devices = set(DISPOSITIVOS_PLANTA)
    slot_ids = {s["id"] for s in DEFAULT_SLOTS if not s.get("readonly")}
    for slot_id in slot_ids:
        device = str(raw.get(slot_id) or DEFAULT_ASSIGNMENTS.get(slot_id, "")).strip().upper()
        if device in valid_devices:
            out[slot_id] = device
        else:
            out[slot_id] = DEFAULT_ASSIGNMENTS[slot_id]
    return out


def _normalizar_zone_labels(raw: Any) -> Dict[str, str]:
    if not isinstance(raw, dict):
        return dict(DEFAULT_ZONE_LABELS)
    out = dict(DEFAULT_ZONE_LABELS)
    legacy_area = raw.get("area")
    if legacy_area is None or not str(legacy_area).strip():
        legacy_area = raw.get("area1") or raw.get("area2")
    if legacy_area is not None and str(legacy_area).strip():
        out["area"] = str(legacy_area).strip()[:80]
    for key in DEFAULT_ZONE_LABELS:
        if key == "area":
            continue
        val = raw.get(key)
        if val is not None and str(val).strip():
            out[key] = str(val).strip()[:80]
    return out


def _clamp_proportion(val: Any, default: float, lo: float = 0.5, hi: float = 2.5) -> float:
    try:
        n = float(val)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, n))


def _normalizar_plan_proportions(raw: Any) -> Dict[str, float]:
    if not isinstance(raw, dict):
        return dict(DEFAULT_PLAN_PROPORTIONS)
    src = raw
    pretunel_min = src.get("pretunel_min_px", DEFAULT_PLAN_PROPORTIONS["pretunel_min_px"])
    try:
        pretunel_min_px = int(pretunel_min)
    except (TypeError, ValueError):
        pretunel_min_px = int(DEFAULT_PLAN_PROPORTIONS["pretunel_min_px"])
    pretunel_min_px = max(100, min(280, pretunel_min_px))
    return {
        "pretunel_col": _clamp_proportion(src.get("pretunel_col"), DEFAULT_PLAN_PROPORTIONS["pretunel_col"]),
        "tunnel_col": _clamp_proportion(src.get("tunnel_col"), DEFAULT_PLAN_PROPORTIONS["tunnel_col"]),
        "right_col": _clamp_proportion(src.get("right_col"), DEFAULT_PLAN_PROPORTIONS["right_col"]),
        "pretunel_min_px": float(pretunel_min_px),
    }


def _normalizar_plan_image(raw: Any) -> Optional[Dict[str, str]]:
    if not isinstance(raw, dict):
        return None
    b64 = raw.get("data_base64")
    if not b64 or not str(b64).strip():
        return None
    try:
        raw_bytes = base64.b64decode(str(b64).strip(), validate=True)
    except (ValueError, binascii.Error):
        return None
    if len(raw_bytes) > MAX_PLAN_IMAGE_BYTES:
        return None
    mime = str(raw.get("mime") or "image/png").strip()[:64]
    return {"mime": mime, "data_base64": base64.b64encode(raw_bytes).decode("ascii")}


def _serializar_layout(doc: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not doc:
        return _layout_por_defecto(True)
    plan_img = doc.get("plan_image")
    has_plan = isinstance(plan_img, dict) and bool(plan_img.get("data_base64"))
    return {
        "modulo": LAYOUT_MODULO,
        "slots": DEFAULT_SLOTS,
        "assignments": _normalizar_assignments(doc.get("assignments")),
        "zone_labels": _normalizar_zone_labels(doc.get("zone_labels")),
        "plan_proportions": _normalizar_plan_proportions(doc.get("plan_proportions")),
        "slot_zone_map": SLOT_ZONE_MAP,
        "dispositivos": DISPOSITIVOS_PLANTA,
        "is_default": False,
        "updated_at": doc.get("updated_at"),
        "has_plan_image": has_plan,
    }


async def obtener_layout_proyectodr() -> Dict[str, Any]:
    doc = await LAYOUT_COLLECTION.find_one({"modulo": LAYOUT_MODULO}, {"_id": 0})
    return _serializar_layout(doc)


async def guardar_layout_proyectodr(payload: Dict[str, Any]) -> Dict[str, Any]:
    ahora = datetime.now()
    set_doc: Dict[str, Any] = {
        "modulo": LAYOUT_MODULO,
        "assignments": _normalizar_assignments(payload.get("assignments")),
        "zone_labels": _normalizar_zone_labels(payload.get("zone_labels")),
        "plan_proportions": _normalizar_plan_proportions(payload.get("plan_proportions")),
        "updated_at": ahora,
    }
    unset: Dict[str, str] = {}
    if payload.get("clear_plan_image"):
        unset["plan_image"] = ""
    else:
        plan_norm = _normalizar_plan_image(payload.get("plan_image"))
        if plan_norm:
            set_doc["plan_image"] = plan_norm

    existente = await LAYOUT_COLLECTION.find_one({"modulo": LAYOUT_MODULO}, {"_id": 1})
    if existente:
        update: Dict[str, Any] = {"$set": set_doc}
        if unset:
            update["$unset"] = unset
        await LAYOUT_COLLECTION.update_one({"modulo": LAYOUT_MODULO}, update)
    else:
        set_doc["created_at"] = ahora
        await LAYOUT_COLLECTION.insert_one(set_doc)
    doc = await LAYOUT_COLLECTION.find_one({"modulo": LAYOUT_MODULO}, {"_id": 0})
    return _serializar_layout(doc)
