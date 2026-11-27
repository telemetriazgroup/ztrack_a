"""Reporte masivo PROYECTO_DR: ZIP con Excel por dispositivo/mes y referencia de zonas."""

from __future__ import annotations

import base64
import io
import json
import re
import zipfile
from calendar import monthrange
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from openpyxl import Workbook

from apiok.database import collection
from apiok.functions.proyectodr_layout import (
    DEFAULT_SLOTS,
    DEFAULT_ZONE_LABELS,
    LAYOUT_COLLECTION,
    LAYOUT_MODULO,
    SLOT_ZONE_MAP,
    obtener_layout_proyectodr,
)
from apiok.functions.termoking import (
    DRISCOLL_ETIQUETAS_D1,
    PROYECTO_DR_DISPOSITIVOS_VALIDOS,
    _sanitizar_fila_proyecto_dr,
    bd_gene_proyecto_dr,
)

API_DATA_TZ_OFFSET = -5


class ReporteCanceladoError(Exception):
    """El usuario canceló el reporte masivo en curso."""


def _msg(lang: str, es: str, en: str) -> str:
    return en if lang == "en" else es
TEMP_FIELDS = frozenset({
    "T_Suministro", "T_Retorno", "T_Evaporador", "T_Condensador", "T_Compresor",
    "T_Ambiente", "T_Usda1", "T_Usda2", "T_Usda3", "T_Usda4", "T_Setpoint",
})

TAG_LABELS: Dict[str, Dict[str, str]] = {
    "es": {
        "T_Suministro": "Temp. Suministro",
        "T_Retorno": "Temp. Retorno",
        "T_Evaporador": "Temp. Evaporador",
        "T_Condensador": "Temp. Condensador",
        "T_Compresor": "Temp. Compresor",
        "T_Ambiente": "Temp. Ambiente",
        "T_Usda1": "USDA 1",
        "T_Usda2": "USDA 2",
        "T_Usda3": "USDA 3",
        "T_Usda4": "USDA 4",
        "P_Humedad": "Humedad (%)",
        "V_Voltaje": "Voltaje (V)",
        "T_Setpoint": "Setpoint",
        "T_PowerState": "Estado numérico",
        "frameDate": "Fecha trama",
        "statusText": "Estado texto",
        "on": "Encendido",
        "off": "Apagado",
        "noData": "Sin dato",
    },
    "en": {
        "T_Suministro": "Supply temp.",
        "T_Retorno": "Return temp.",
        "T_Evaporador": "Evaporator temp.",
        "T_Condensador": "Condenser temp.",
        "T_Compresor": "Compressor temp.",
        "T_Ambiente": "Ambient temp.",
        "T_Usda1": "USDA 1",
        "T_Usda2": "USDA 2",
        "T_Usda3": "USDA 3",
        "T_Usda4": "USDA 4",
        "P_Humedad": "Humidity (%)",
        "V_Voltaje": "Voltage (V)",
        "T_Setpoint": "Setpoint",
        "T_PowerState": "Power state",
        "frameDate": "Frame date",
        "statusText": "Status text",
        "on": "On",
        "off": "Off",
        "noData": "No data",
    },
}

MES_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _format_gmt_label(offset: int) -> str:
    if offset == 0:
        return "GMT"
    return f"GMT+{offset}" if offset > 0 else f"GMT{offset}"


def _parse_data_date_to_utc_ms(iso: Any) -> Optional[int]:
    if not iso:
        return None
    if isinstance(iso, datetime):
        iso = iso.isoformat()
    texto = str(iso).strip()
    if texto.endswith("Z") or re.search(r"[+-]\d{2}:\d{2}$", texto):
        try:
            dt = datetime.fromisoformat(texto.replace("Z", "+00:00"))
            return int(dt.timestamp() * 1000)
        except ValueError:
            return None
    normalizado = texto.replace(" ", "T") if "T" not in texto else texto
    parts = normalizado.split("T")
    date_part = parts[0]
    time_part = parts[1] if len(parts) > 1 else "00:00:00"
    try:
        y, m, d = [int(x) for x in date_part.split("-")]
        tb = time_part.replace("Z", "").split(":")
        hh = int(tb[0]) if len(tb) > 0 else 0
        mm = int(tb[1]) if len(tb) > 1 else 0
        ss = int(float(tb[2])) if len(tb) > 2 else 0
    except (ValueError, IndexError):
        return None
    from datetime import timezone

    utc_dt = datetime(y, m, d, hh, mm, ss, tzinfo=timezone.utc)
    # Reloj GMT-5 almacenado como naive → UTC
    utc_ms = int(utc_dt.timestamp() * 1000) - API_DATA_TZ_OFFSET * 3600000
    return utc_ms


def _utc_ms_to_wall_parts(utc_ms: int, offset_hours: int) -> Tuple[int, int, int, int, int, int]:
    wall_ms = utc_ms + offset_hours * 3600000
    dt = datetime.utcfromtimestamp(wall_ms / 1000.0)
    return dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second


def _format_display_date(iso: Any, tz_offset: int) -> str:
    utc_ms = _parse_data_date_to_utc_ms(iso)
    if utc_ms is None:
        return "—"
    y, m, d, hh, mm, ss = _utc_ms_to_wall_parts(utc_ms, tz_offset)
    return f"{d:02d}/{m:02d}/{y} {hh:02d}:{mm:02d}:{ss:02d} {_format_gmt_label(tz_offset)}"


def _celsius_to_display(celsius_val: Any, temp_unit: str) -> Optional[float]:
    if celsius_val is None or celsius_val == "":
        return None
    try:
        n = float(celsius_val)
    except (TypeError, ValueError):
        return None
    if temp_unit == "F":
        return (n * 9.0 / 5.0) + 32.0
    return n


def _power_text(val: Any, lang: str) -> str:
    labels = TAG_LABELS.get(lang, TAG_LABELS["es"])
    if val is None or val == "":
        return labels["noData"]
    try:
        n = int(float(val))
    except (TypeError, ValueError):
        return str(val)
    if n == 1:
        return labels["on"]
    if n == 0:
        return labels["off"]
    return str(n)


def _month_bounds(year: int, month: int) -> Tuple[datetime, datetime]:
    last_day = monthrange(year, month)[1]
    inicio = datetime(year, month, 1, 0, 0, 0)
    fin = datetime(year, month, last_day, 23, 59, 59)
    return inicio, fin


def _parse_month_key(key: str) -> Tuple[int, int]:
    year_s, month_s = key.split("-")
    return int(year_s), int(month_s)


def _etiqueta_label(field: str, temp_unit: str, lang: str) -> str:
    base = TAG_LABELS.get(lang, TAG_LABELS["es"]).get(field, field)
    if field in TEMP_FIELDS:
        sym = "°F" if temp_unit == "F" else "°C"
        return f"{base} ({sym})"
    return base


async def _fetch_month_rows(dispositivo: str, year: int, month: int) -> List[Dict[str, Any]]:
    inicio, fin = _month_bounds(year, month)
    destino = collection(bd_gene_proyecto_dr(dispositivo))
    rows: List[Dict[str, Any]] = []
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
        rows.append(_sanitizar_fila_proyecto_dr(fila))
    return rows


def _sort_rows_desc(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    def sort_key(r: Dict[str, Any]) -> int:
        ms = _parse_data_date_to_utc_ms(r.get("fecha_trama") or r.get("fecha"))
        return ms if ms is not None else 0

    return sorted(rows, key=sort_key, reverse=True)


def _rows_to_xlsx_bytes(
    rows: List[Dict[str, Any]],
    *,
    tz_offset: int,
    temp_unit: str,
    lang: str,
) -> bytes:
    labels = TAG_LABELS.get(lang, TAG_LABELS["es"])
    sym = "°F" if temp_unit == "F" else "°C"
    headers = [
        f"{labels['frameDate']} ({_format_gmt_label(tz_offset)})",
        *[_etiqueta_label(f, temp_unit, lang) for f in DRISCOLL_ETIQUETAS_D1],
        labels["statusText"],
    ]

    wb = Workbook(write_only=True)
    ws = wb.create_sheet("datos")
    ws.append(headers)

    for row in _sort_rows_desc(rows):
        power = _power_text(row.get("T_PowerState"), lang)
        line: List[Any] = [_format_display_date(row.get("fecha_trama") or row.get("fecha"), tz_offset)]
        for field in DRISCOLL_ETIQUETAS_D1:
            val = row.get(field)
            if val is None:
                line.append("")
                continue
            if field in TEMP_FIELDS:
                disp = _celsius_to_display(val, temp_unit)
                line.append(round(disp, 1) if disp is not None else "")
            elif field == "V_Voltaje":
                try:
                    line.append(int(round(float(val))))
                except (TypeError, ValueError):
                    line.append("")
            else:
                line.append(val)
        line.append(power)
        ws.append(line)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _device_zone_map(layout: Dict[str, Any]) -> Dict[str, str]:
    assignments = layout.get("assignments") or {}
    zone_labels = layout.get("zone_labels") or DEFAULT_ZONE_LABELS
    out: Dict[str, str] = {}
    for slot_id, device in assignments.items():
        zone_key = SLOT_ZONE_MAP.get(slot_id)
        if not zone_key or zone_key == "label":
            continue
        zname = zone_labels.get(zone_key, DEFAULT_ZONE_LABELS.get(zone_key, zone_key))
        out[str(device).upper()] = zname
    return out


def _layout_readme(layout: Dict[str, Any], lang: str) -> str:
    zone_map = _device_zone_map(layout)
    zone_labels = layout.get("zone_labels") or DEFAULT_ZONE_LABELS
    lines = [
        "TUNEL ZTRACK — Referencia de zonas y equipos",
        "================================================",
        "",
    ]
    if lang == "en":
        lines[0] = "TUNEL ZTRACK — Zone and device reference"
        lines.append("Each device folder in this ZIP corresponds to one reefer unit.")
        lines.append("Device → zone on plant layout:")
    else:
        lines.append("Cada carpeta de dispositivo en este ZIP corresponde a una máquina reefer.")
        lines.append("Equipo → zona en el plano de planta:")
    lines.append("")
    for dev in sorted(zone_map.keys()):
        lines.append(f"  {dev}  →  {zone_map[dev]}")
    lines.extend(["", "Sectores (nombres configurables):", ""])
    for key in ("pretunel", "tunnel", "area", "loading"):
        lines.append(f"  {key}: {zone_labels.get(key, DEFAULT_ZONE_LABELS.get(key, key))}")
    lines.extend(["", "Plano lógico (slots):", ""])
    assignments = layout.get("assignments") or {}
    for slot in DEFAULT_SLOTS:
        if slot.get("readonly") or slot.get("zone") == "label":
            continue
        sid = slot["id"]
        dev = assignments.get(sid, "—")
        zk = SLOT_ZONE_MAP.get(sid, "")
        lines.append(f"  slot {sid} ({zk}): {dev}")
    lines.extend([
        "",
        "Filtros aplicados (igual que gráficas):",
        "  Lecturas fuera de rango por campo → vacío en Excel.",
        "  Temperaturas almacenadas en °C; exportación según unidad elegida.",
        f"  Fechas mostradas en {_format_gmt_label(layout.get('_tz', -5))}.",
    ])
    return "\n".join(lines)


async def _plan_image_from_db() -> Optional[Tuple[bytes, str, str]]:
    doc = await LAYOUT_COLLECTION.find_one({"modulo": LAYOUT_MODULO}, {"plan_image": 1, "_id": 0})
    if not doc:
        return None
    img = doc.get("plan_image")
    if not isinstance(img, dict):
        return None
    b64 = img.get("data_base64")
    if not b64:
        return None
    try:
        raw = base64.b64decode(b64, validate=True)
    except ValueError:
        return None
    if len(raw) > 2_500_000:
        return None
    mime = str(img.get("mime") or "image/png")[:64]
    ext = "png"
    if "jpeg" in mime or "jpg" in mime:
        ext = "jpg"
    elif "webp" in mime:
        ext = "webp"
    return raw, mime, ext


def _decode_upload_image(data_b64: Optional[str], mime: Optional[str]) -> Optional[Tuple[bytes, str, str]]:
    if not data_b64:
        return None
    try:
        raw = base64.b64decode(data_b64, validate=True)
    except ValueError:
        return None
    if len(raw) > 2_500_000:
        raise ValueError("La imagen del plano supera el tamaño máximo (2.5 MB).")
    mime_s = str(mime or "image/png")[:64]
    ext = "png"
    if "jpeg" in mime_s or "jpg" in mime_s:
        ext = "jpg"
    elif "webp" in mime_s:
        ext = "webp"
    return raw, mime_s, ext


def _check_cancelled(job: Any) -> None:
    if job is not None and getattr(job, "is_cancelled", lambda: False)():
        raise ReporteCanceladoError()


async def generar_reporte_masivo_zip(
    payload: Dict[str, Any],
    job: Any = None,
) -> Tuple[bytes, str]:
    dispositivos = [str(d).strip().upper() for d in payload.get("dispositivos") or []]
    meses = [str(m).strip() for m in payload.get("meses") or []]
    tz_offset = int(payload.get("tz_offset", -5))
    temp_unit = str(payload.get("temp_unit", "F")).upper()
    if temp_unit not in ("F", "C"):
        temp_unit = "F"
    lang = str(payload.get("lang", "es"))
    if lang not in ("es", "en"):
        lang = "es"
    incluir_plano_guardado = bool(payload.get("incluir_plano_guardado", True))

    if not dispositivos:
        raise ValueError("Seleccione al menos un dispositivo.")
    if not meses:
        raise ValueError("Seleccione al menos un mes.")
    for d in dispositivos:
        if d not in PROYECTO_DR_DISPOSITIVOS_VALIDOS:
            raise ValueError(f"Dispositivo no válido: {d}")
    for m in meses:
        if not MES_RE.match(m):
            raise ValueError(f"Mes no válido (use YYYY-MM): {m}")

    total_files = len(dispositivos) * len(meses)
    total_steps = max(1, 2 + total_files + 1)
    if job is not None:
        job.total_steps = total_steps
        job.set_progress(0, _msg(lang, "Preparando reporte…", "Preparing report…"))

    _check_cancelled(job)

    layout = await obtener_layout_proyectodr()
    layout["_tz"] = tz_offset

    if job is not None:
        job.set_progress(1, _msg(lang, "Cargando layout y zonas…", "Loading layout and zones…"))
    _check_cancelled(job)

    upload_img = _decode_upload_image(
        payload.get("plan_image_base64"),
        payload.get("plan_image_mime"),
    )
    saved_img = await _plan_image_from_db() if incluir_plano_guardado and not upload_img else None
    plan_img = upload_img or saved_img

    manifest: Dict[str, Any] = {
        "generado": datetime.now().isoformat(),
        "dispositivos": dispositivos,
        "meses": meses,
        "tz_offset": tz_offset,
        "temp_unit": temp_unit,
        "lang": lang,
        "filtros": "PROYECTO_DR_RANGOS_CAMPO (mismos que gráficas)",
        "archivos": [],
    }

    buf = io.BytesIO()
    step = 2
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("_LEEME/ZONAS_Y_LAYOUT.txt", _layout_readme(layout, lang))
        zf.writestr("_LEEME/layout.json", json.dumps({
            "assignments": layout.get("assignments"),
            "zone_labels": layout.get("zone_labels"),
            "slot_zone_map": SLOT_ZONE_MAP,
            "device_zone": _device_zone_map(layout),
        }, indent=2, ensure_ascii=False))

        if plan_img:
            raw, _mime, ext = plan_img
            zf.writestr(f"_LEEME/plano_planta.{ext}", raw)

        for dispositivo in dispositivos:
            for mes_key in sorted(meses):
                _check_cancelled(job)
                year, month = _parse_month_key(mes_key)
                if job is not None:
                    job.set_progress(
                        step,
                        _msg(
                            lang,
                            f"{dispositivo} · {mes_key}: consultando y validando datos…",
                            f"{dispositivo} · {mes_key}: fetching and validating data…",
                        ),
                    )
                rows = await _fetch_month_rows(dispositivo, year, month)
                _check_cancelled(job)
                if job is not None:
                    job.set_progress(
                        step,
                        _msg(
                            lang,
                            f"{dispositivo} · {mes_key}: generando Excel ({len(rows)} registros filtrados)…",
                            f"{dispositivo} · {mes_key}: building Excel ({len(rows)} filtered rows)…",
                        ),
                    )
                xlsx = _rows_to_xlsx_bytes(
                    rows,
                    tz_offset=tz_offset,
                    temp_unit=temp_unit,
                    lang=lang,
                )
                path = f"{dispositivo}/{mes_key}.xlsx"
                zf.writestr(path, xlsx)
                manifest["archivos"].append({
                    "path": path,
                    "registros": len(rows),
                })
                step += 1

        _check_cancelled(job)
        if job is not None:
            job.set_progress(
                step,
                _msg(lang, "Empaquetando ZIP…", "Packaging ZIP…"),
            )
        zf.writestr("_LEEME/manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))

    _check_cancelled(job)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"TUNEL_ZTRACK_reporte_{stamp}.zip"
    return buf.getvalue(), filename
