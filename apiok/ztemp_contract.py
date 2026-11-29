"""
Contrato de integración z_temp ↔ :9051.

- Spec estable para adaptar clientes
- Suite de pruebas que produce un JSON descargable
- Evaluador del JSON para concluir si el match está OK
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from apiok.functions.termoking import CAMPOS_DETALLE_ESPERADOS as CAMPOS_TK
from apiok.functions.tunel import CAMPOS_DETALLE_ESPERADOS as CAMPOS_TU

# Starcool oficial (construir_objeto_starcool_oficial) — campos de telemetría
CAMPOS_SC = [
    "set_point", "temp_supply_1", "temp_supply_2", "return_air", "evaporation_coil",
    "ambient_air", "cargo_1_temp", "cargo_2_temp", "cargo_3_temp", "cargo_4_temp",
    "relative_humidity", "line_voltage", "line_frequency", "co2_reading", "o2_reading",
    "battery_voltage", "power_kwh", "alarm_present", "capacity_load", "power_state",
    "humidity_control", "humidity_set_point", "fresh_air_ex_mode", "fresh_air_ex_rate",
    "set_point_o2", "set_point_co2", "ethylene", "sp_ethyleno", "stateProcess",
    "modelo", "codigo_unidad", "created_at", "imei",
]

ITEM_KEYS = [
    "imei",
    "estado_conexion",
    "ultima_actualizacion",
    "minutos_desde_ultimo_dato",
    "power_state_texto",
    "en_rango",
    "en_defrost",
    "ultimo_dato",
]

ORIGENES = (
    {
        "id": "termoking",
        "label": "TermoKing",
        "general": "/TermoKing/ultimo_estado_dispositivos/",
        "general_antes": "/TermoKing/ultimo_estado_dispositivos/",
        "detalle": "/TermoKing/ConsultarUltimaTrama/{imei}",
        "historico": "/TermoKing/buscar_datos_oficiales/{imei}",
        "campos_detalle": CAMPOS_TK,
        "view_default_nuevo": "full",
    },
    {
        "id": "tunel",
        "label": "Túnel",
        "general": "/Tunel/ultimo_estado_dispositivos/",
        "general_antes": "/Tunel/ultimo_estado_dispositivos/",
        "detalle": None,
        "historico": "/Tunel/buscar_datos_oficiales/{imei}",
        "campos_detalle": CAMPOS_TU,
        "view_default_nuevo": "full",
    },
    {
        "id": "starcool",
        "label": "Starcool",
        "general": "/Starcool/dispositivos/",
        "general_antes": "/Starcool/dispositivos/",
        "detalle": "/Starcool/ultimo_dato/{imei}",
        "historico": "/Starcool/buscar_datos_oficiales/{imei}",
        "campos_detalle": CAMPOS_SC,
        "view_default_nuevo": "full",
    },
)


def contract_spec() -> dict:
    return {
        "version": "1.0",
        "port": 9051,
        "documento": "consideracion_api_9051.md",
        "antes": {
            "consumo": [
                "GET generales SIN ?view= (payload reducido / lento en Starcool)",
                "Completar campos faltantes con detalle/histórico por IMEI (N+1)",
                "Starcool legacy opcional en :9112",
            ],
            "problemas": [
                "ultimo_dato incompleto vs detalle",
                "Starcool general ~12s",
                "Riesgo de tumbar :9051 con jobs embebidos",
            ],
        },
        "ahora": {
            "consumo_recomendado": [
                "GET {general}?view=full  → fuente principal del dashboard",
                "GET {general}?view=compact → solo listas livianas / ops",
                "Detalle/histórico SOLO bajo demanda (un IMEI, rango de fechas)",
            ],
            "shape_item": ITEM_KEYS,
            "view_full": "ultimo_dato = documento oficial completo (paridad con detalle)",
            "view_compact": "ultimo_dato = subset operativo",
            "origenes": [
                {
                    "id": o["id"],
                    "label": o["label"],
                    "endpoint_general": o["general"] + "?view=full",
                    "endpoint_compact": o["general"] + "?view=compact",
                    "detalle": o["detalle"],
                    "historico": o["historico"],
                    "campos_ultimo_dato_esperados": o["campos_detalle"],
                }
                for o in ORIGENES
            ],
        },
        "breaking_changes": [
            {
                "cambio": "default view=full en TermoKing y Túnel (antes implícito compact/reducido)",
                "accion_z_temp": "usar ?view=full explícito; dejar de pedir detalle por IMEI para campos de flota",
            },
            {
                "cambio": "Starcool general lee fleet_latest_starcool (rápido) con payload full",
                "accion_z_temp": "mantener /Starcool/dispositivos/?view=full; no complementar con N+1",
            },
            {
                "cambio": "Jobs pesados fuera de HTTP (workers decode/biz)",
                "accion_z_temp": "ninguno en lectura; cron de proceso puede seguir igual",
            },
        ],
        "checklist_match": [
            "Cambiar URLs de flota a ?view=full",
            "Mapear dispositivos[].ultimo_dato.* a los mismos campos del detalle histórico",
            "Eliminar loops de detalle por IMEI en pantallas de flota",
            "Usar resumen.online/wait/offline del general",
            "Reservar buscar_datos_oficiales / ultimo_dato/{imei} para histórico",
            "Correr suite /ops/ztemp.html y entregar el JSON al equipo :9051",
        ],
    }


def _http_get(url: str, timeout: float = 25.0) -> tuple[int, Any, float]:
    t0 = time.perf_counter()
    try:
        with urlopen(url, timeout=timeout) as r:
            body = r.read()
            ms = round((time.perf_counter() - t0) * 1000, 1)
            import json

            try:
                data = json.loads(body.decode("utf-8"))
            except Exception:
                data = {"_raw": body[:200].decode("utf-8", errors="replace")}
            return int(r.status), data, ms
    except HTTPError as e:
        ms = round((time.perf_counter() - t0) * 1000, 1)
        try:
            data = e.read().decode("utf-8", errors="replace")[:500]
        except Exception:
            data = str(e)
        return int(e.code or 0), {"error": data}, ms
    except Exception as e:
        ms = round((time.perf_counter() - t0) * 1000, 1)
        return 0, {"error": f"{type(e).__name__}: {e}"}, ms


def _unwrap(payload: Any) -> Any:
    if isinstance(payload, dict) and "data" in payload:
        return payload.get("data")
    return payload


def _pick_device(data: Any) -> Optional[dict]:
    if not isinstance(data, dict):
        return None
    dispositivos = data.get("dispositivos") or []
    if not dispositivos:
        return None
    # prefer one with richest ultimo_dato
    best = None
    best_n = -1
    for d in dispositivos:
        ud = d.get("ultimo_dato") if isinstance(d, dict) else None
        n = len(ud) if isinstance(ud, dict) else 0
        if n > best_n:
            best = d
            best_n = n
    return best


def run_integration_suite(base_url: str = "http://127.0.0.1:9051") -> dict:
    base = base_url.rstrip("/")
    tests: list[dict] = []
    ts = datetime.now(timezone.utc).isoformat()

    # health
    code, body, ms = _http_get(f"{base}/health")
    tests.append(
        {
            "id": "health",
            "name": "HTTP /health",
            "pass": code == 200 and (body.get("status") in ("healthy", "degraded") if isinstance(body, dict) else False),
            "http_code": code,
            "ms": ms,
            "detail": body if isinstance(body, dict) else {"body": body},
        }
    )

    for origen in ORIGENES:
        oid = origen["id"]
        expected = set(origen["campos_detalle"])
        for view in ("full", "compact"):
            path = f"{origen['general']}?view={view}"
            code, body, ms = _http_get(f"{base}{path}")
            data = _unwrap(body)
            device = _pick_device(data)
            resumen = data.get("resumen") if isinstance(data, dict) else None
            ud = (device or {}).get("ultimo_dato") if device else {}
            ud_keys = set(ud.keys()) if isinstance(ud, dict) else set()
            item_ok = bool(device) and all(k in device for k in ITEM_KEYS)
            missing = sorted(expected - ud_keys) if view == "full" else []
            # full: require majority of expected fields present when hay telemetría
            coverage = round(100.0 * len(ud_keys & expected) / max(1, len(expected)), 1)
            has_telemetry = any(
                ud.get(k) is not None
                for k in ("set_point", "return_air", "temp_supply_1", "created_at", "fecha")
            ) if isinstance(ud, dict) else False
            passed = (
                code == 200
                and isinstance(resumen, dict)
                and item_ok
                and (
                    (view == "compact" and len(ud_keys) >= 10)
                    or (view == "full" and (not has_telemetry or coverage >= 55))
                )
            )
            tests.append(
                {
                    "id": f"{oid}_general_{view}",
                    "name": f"{origen['label']} general view={view}",
                    "pass": passed,
                    "http_code": code,
                    "ms": ms,
                    "path": path,
                    "total_dispositivos": (resumen or {}).get("total_dispositivos") if isinstance(resumen, dict) else 0,
                    "sample_imei": (device or {}).get("imei"),
                    "ultimo_dato_fields": len(ud_keys),
                    "coverage_pct_vs_detalle": coverage if view == "full" else None,
                    "missing_vs_detalle": missing[:40] if view == "full" else [],
                    "has_telemetry_sample": has_telemetry,
                    "item_shape_ok": item_ok,
                    "warn": (
                        None
                        if has_telemetry or view != "full"
                        else "snapshot sin telemetría en sample local; re-probar tras decode en prod"
                    ),
                }
            )

        # latencia presupuesto full
        full_test = next(t for t in tests if t["id"] == f"{oid}_general_full")
        budget = 2000 if oid == "starcool" else 800
        tests.append(
            {
                "id": f"{oid}_latency_budget",
                "name": f"{origen['label']} latencia view=full < {budget}ms",
                "pass": full_test["http_code"] == 200 and full_test["ms"] < budget,
                "ms": full_test["ms"],
                "budget_ms": budget,
            }
        )

        # detalle puntual si hay imei
        imei = full_test.get("sample_imei")
        if origen["detalle"] and imei:
            dpath = origen["detalle"].format(imei=imei)
            code, body, ms = _http_get(f"{base}{dpath}")
            tests.append(
                {
                    "id": f"{oid}_detalle",
                    "name": f"{origen['label']} detalle puntual",
                    "pass": code in (200, 404) or (isinstance(body, dict) and body.get("code") in (200, 404)),
                    "http_code": code,
                    "ms": ms,
                    "path": dpath,
                    "note": "detalle es opcional para flota; solo histórico/puntual",
                }
            )

    passed = sum(1 for t in tests if t.get("pass"))
    failed = [t["id"] for t in tests if not t.get("pass")]
    warns = [t["id"] for t in tests if t.get("warn")]
    # Alinear con evaluate_report: sin telemetría rica → WARN aunque shape pase
    preview = {
        "tests": tests,
        "summary": {"passed": passed, "failed": len(failed), "failed_ids": failed, "warn_ids": warns},
    }
    verdict = evaluate_report(preview)["verdict"]

    return {
        "suite": "ztemp_9051_integration",
        "version": "1.0",
        "base_url": base,
        "ts": ts,
        "verdict": verdict,
        "summary": {
            "total": len(tests),
            "passed": passed,
            "failed": len(failed),
            "failed_ids": failed,
            "warn_ids": warns,
        },
        "tests": tests,
        "contract": contract_spec(),
        "instrucciones": {
            "para_z_temp": "Descargar este JSON y adaptar clientes según contract.ahora + checklist_match",
            "para_9051": "Pegar este JSON en el chat del agente para concluir integración",
        },
    }


def evaluate_report(report: dict) -> dict:
    if not isinstance(report, dict):
        return {"verdict": "FAIL", "reason": "JSON inválido"}
    tests = report.get("tests") or []
    if not tests:
        return {"verdict": "FAIL", "reason": "Sin tests en el reporte"}
    failed = [t for t in tests if not t.get("pass")]
    warns = [t for t in tests if t.get("warn")]
    hard = [
        t
        for t in failed
        if not (t.get("warn") and "sin telemetría" in str(t.get("warn")))
    ]
    coverage_ok = [
        t
        for t in tests
        if str(t.get("id", "")).endswith("_general_full")
        and t.get("has_telemetry_sample")
        and (t.get("coverage_pct_vs_detalle") or 0) >= 55
    ]
    if hard:
        verdict = "FAIL"
        reason = f"{len(hard)} pruebas duras fallaron: {[t.get('id') for t in hard]}"
    elif not coverage_ok and any(str(t.get("id", "")).endswith("_general_full") for t in tests):
        verdict = "WARN"
        reason = "HTTP/shape OK pero falta telemetría rica en snapshots (correr decode y repetir en prod)"
    elif failed:
        verdict = "WARN"
        reason = "Fallos menores / warnings; revisar failed_ids"
    else:
        verdict = "PASS"
        reason = "Suite OK: generales view=full listos para z_temp"
    return {
        "verdict": verdict,
        "reason": reason,
        "passed": sum(1 for t in tests if t.get("pass")),
        "total": len(tests),
        "failed_ids": [t.get("id") for t in failed],
        "warn_ids": [t.get("id") for t in warns],
        "coverage_ok_origenes": [t.get("id") for t in coverage_ok],
        "recomendacion_z_temp": (
            "Adoptar ?view=full y dejar de completar por detalle IMEI en flota"
            if verdict in ("PASS", "WARN")
            else "No cerrar integración hasta corregir failed_ids"
        ),
        "ts": datetime.now(timezone.utc).isoformat(),
    }
