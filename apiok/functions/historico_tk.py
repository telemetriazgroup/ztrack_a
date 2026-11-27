"""
ZGroup — Procesador de estados históricos de telemetría
=========================================================
Responsabilidad: mantener en General_dispositivos los campos de
estado histórico que requieren tracking de cambios:

  - power_state        → ultima_fecha_encendido / ultimo_fecha_apagado
  - fresh_air_ex_mode  → modo_actual + ultimo_modo_0/1/2 (cuándo entró en cada modo)
  - alarmas            → numero_alarma + lista de activas con codigo y fecha_inicio
  - compress_coil_1    → estado normal/critico + fecha desde cuando está en cada estado
  - set_point          )
  - set_point_co2      ) → {valor, fecha, anterior: {valor, fecha}}
  - set_point_o2       )
  - humidity_set_point )

Diseño:
  • Un solo update_one con $set batch al final (sin N roundtrips).
  • Lógica pura separada de I/O → fácil de testear.
  • Manejo explícito de errores de sensores ("E00", "E01", etc.).
"""

from datetime import datetime, timezone
from typing import Any

from pymongo import MongoClient
from pymongo.collection import Collection

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

SETPOINT_FIELDS = ("set_point", "set_point_co2", "set_point_o2", "humidity_set_point")

ERROR_PREFIX = "E"  # Valores de error del sensor, ej. "E01", "E98"

COMPRESS_COIL_UMBRAL = 100.0  # °C — por encima: crítico, por debajo: normal


# ---------------------------------------------------------------------------
# Helpers de validación
# ---------------------------------------------------------------------------

def _is_sensor_error(value: Any) -> bool:
    """Devuelve True si el valor es un código de error del sensor."""
    if isinstance(value, str) and value.startswith(ERROR_PREFIX):
        return True
    return False


def _parse_fecha(raw_fecha: Any) -> datetime | None:
    """
    Convierte la fecha del JSON de la trama al tipo datetime.

    El JSON llega con:
        "fecha": {"$date": "2026-04-07T14:47:24.120Z"}
    o directamente como string ISO.
    """
    if raw_fecha is None:
        return None
    if isinstance(raw_fecha, datetime):
        return raw_fecha
    if isinstance(raw_fecha, dict) and "$date" in raw_fecha:
        raw_fecha = raw_fecha["$date"]
    if isinstance(raw_fecha, str):
        raw_fecha = raw_fecha.replace("Z", "+00:00")
        return datetime.fromisoformat(raw_fecha)
    return None


# ---------------------------------------------------------------------------
# Lógica pura de cálculo de cambios
# ---------------------------------------------------------------------------

def compute_power_updates(
    new_state: int,
    trama_fecha: datetime,
    existing: dict,
) -> dict:
    """
    Calcula qué campos de encendido/apagado deben actualizarse.

    Reglas:
      - Si no hay estado previo → registrar la fecha según el estado actual.
      - Si cambió el estado (0→1 ó 1→0) → registrar la fecha de la transición.
      - Si no cambió → no tocar las fechas (sólo actualizar ultimo_power_state).

    Siempre actualiza ultimo_power_state para el próximo ciclo.
    """
    updates: dict = {}
    prev_state = existing.get("ultimo_power_state")  # None si es primera vez

    if prev_state is None:
        # Primera trama: establecer fecha inicial según el estado que llegó.
        if new_state == 1:
            updates["ultima_fecha_encendido"] = trama_fecha
        else:
            updates["ultimo_fecha_apagado"] = trama_fecha

    elif prev_state != new_state:
        # Hubo una transición: registrar el momento exacto del cambio.
        if new_state == 1:
            updates["ultima_fecha_encendido"] = trama_fecha
        else:
            updates["ultimo_fecha_apagado"] = trama_fecha

    # Siempre sincronizar para la próxima comparación.
    updates["ultimo_power_state"] = new_state
    return updates


def compute_fresh_air_updates(
    new_mode: int,
    trama_fecha: datetime,
    existing: dict,
) -> dict:
    """
    Calcula la actualización de fresh_air_ex_mode.

    Modos válidos: 0 = desactivado, 1 = manual, 2 = automático.

    Estructura en MongoDB:
        "fresh_air_ex_mode": {
            "modo_actual":      <0|1|2>,
            "fecha_modo_actual": <datetime>,   # cuándo entró en el modo actual
            "ultimo_modo_0":     <datetime|None>,
            "ultimo_modo_1":     <datetime|None>,
            "ultimo_modo_2":     <datetime|None>,
        }

    Reglas:
      - Solo escribe en MongoDB cuando el modo cambia (o es la primera trama).
      - Al entrar en un modo nuevo, se registra la fecha de ese modo
        en el campo correspondiente (ultimo_modo_X).
      - Sin transición → retorna vacío (no toca el documento).
    """
    VALID_MODES = (0, 1, 2)
    if new_mode not in VALID_MODES:
        return {}  # Valor inesperado, ignorar

    block: dict | None = existing.get("fresh_air_ex_mode")

    if block is None:
        # Primera trama: inicializar todos los modos en None salvo el actual.
        nuevo_block = {
            "modo_actual": new_mode,
            "fecha_modo_actual": trama_fecha,
            "ultimo_modo_0": trama_fecha if new_mode == 0 else None,
            "ultimo_modo_1": trama_fecha if new_mode == 1 else None,
            "ultimo_modo_2": trama_fecha if new_mode == 2 else None,
        }
        return {"fresh_air_ex_mode": nuevo_block}

    prev_mode = block.get("modo_actual")

    if prev_mode == new_mode:
        return {}  # Sin transición, no escribir nada

    # Hubo cambio de modo: actualizar fecha del modo nuevo y el modo actual.
    nuevo_block = {
        **block,                          # preservar fechas de otros modos
        "modo_actual": new_mode,
        "fecha_modo_actual": trama_fecha,
        f"ultimo_modo_{new_mode}": trama_fecha,
    }
    return {"fresh_air_ex_mode": nuevo_block}


ALARM_SLOTS = tuple(f"alarma_{i:02d}" for i in range(1, 11))  # alarma_01 … alarma_10


def compute_alarm_updates(
    trama: dict,
    trama_fecha: datetime,
    existing: dict,
) -> dict:
    """
    Calcula la actualización del bloque de alarmas activas.

    Estructura en MongoDB:
        "alarmas": {
            "numero_alarma": 2,
            "activas": [
                {"slot": "alarma_01", "codigo": 130, "fecha_inicio": <datetime>},
                {"slot": "alarma_02", "codigo": 45,  "fecha_inicio": <datetime>},
            ]
        }

    Reglas:
      - numero_alarma null → se trata como 0 (sin alarmas activas).
      - Solo se leen los N primeros slots (alarma_01 … alarma_0N).
      - Si el slot ya existía con el MISMO código → se preserva fecha_inicio.
      - Si el slot es nuevo O el código cambió → fecha_inicio = trama_fecha.
      - Slots que desaparecen (N decreció) se eliminan de la lista.
      - Si numero_alarma y todos los códigos activos son iguales al estado
        previo → retorna vacío (sin write en MongoDB).
    """
    raw_n = trama.get("numero_alarma")
    numero_alarma = int(raw_n) if raw_n is not None else 0

    # Índice {slot → entrada existente} para lookup O(1).
    prev_block: dict = existing.get("alarmas") or {}
    prev_activas: list[dict] = prev_block.get("activas") or []
    prev_index: dict[str, dict] = {e["slot"]: e for e in prev_activas}

    # Construir la nueva lista de activas.
    nuevas_activas: list[dict] = []
    changed = False

    for i in range(1, numero_alarma + 1):
        slot = f"alarma_{i:02d}"
        codigo = trama.get(slot)

        if codigo is None:
            # Slot declarado activo pero sin código: ignorar ese slot.
            continue

        prev_entry = prev_index.get(slot)

        if prev_entry is not None and prev_entry.get("codigo") == codigo:
            # Misma alarma en el mismo slot → conservar fecha_inicio original.
            nuevas_activas.append(prev_entry)
        else:
            # Alarma nueva o código distinto en este slot.
            nuevas_activas.append({
                "slot": slot,
                "codigo": codigo,
                "fecha_inicio": trama_fecha,
            })
            changed = True

    # Detectar si cambió el número de alarmas o algún slot desapareció.
    if not changed:
        prev_n = prev_block.get("numero_alarma", 0) or 0
        if prev_n != numero_alarma or len(prev_activas) != len(nuevas_activas):
            changed = True

    if not changed:
        return {}

    return {
        "alarmas": {
            "numero_alarma": numero_alarma,
            "activas": nuevas_activas,
        }
    }


def compute_compress_coil_updates(
    valor: float,
    trama_fecha: datetime,
    existing: dict,
) -> dict:
    """
    Registra el estado del compresor según compress_coil_1.

    Umbral: COMPRESS_COIL_UMBRAL (100 °C).
      - valor <= umbral → estado "normal"
      - valor >  umbral → estado "critico"

    Estructura en MongoDB:
        "compress_coil_1": {
            "estado":              "normal" | "critico",
            "valor_actual":        <float>,
            "fecha_inicio_estado": <datetime>,   # cuándo entró en el estado actual
            "fecha_ultimo_critico": <datetime|None>,  # última vez que fue > 100
            "fecha_ultimo_normal":  <datetime|None>,  # última vez que volvió a <= 100
        }

    Reglas:
      - Si es la primera trama → inicializar con el estado del valor recibido.
      - Si el estado NO cambió → solo actualizar valor_actual (sin tocar fechas).
      - Si el estado CAMBIÓ → actualizar estado, fecha_inicio_estado y
        el campo fecha_ultimo_X correspondiente al estado nuevo.
      - Siempre escribe si el valor_actual difiere (para tener el último dato).
    """
    nuevo_estado = "critico" if valor > COMPRESS_COIL_UMBRAL else "normal"
    block: dict | None = existing.get("compress_coil_1")

    if block is None:
        # Primera trama: inicializar.
        return {
            "compress_coil_1": {
                "estado": nuevo_estado,
                "valor_actual": valor,
                "fecha_inicio_estado": trama_fecha,
                "fecha_ultimo_critico": trama_fecha if nuevo_estado == "critico" else None,
                "fecha_ultimo_normal":  trama_fecha if nuevo_estado == "normal"  else None,
            }
        }

    prev_estado  = block.get("estado")
    prev_valor   = block.get("valor_actual")

    # Si ni el estado ni el valor cambiaron, no hay nada que escribir.
    if prev_estado == nuevo_estado and prev_valor == valor:
        return {}

    nuevo_block = {**block, "valor_actual": valor}

    if prev_estado != nuevo_estado:
        # Transición de estado: registrar cuándo empezó el nuevo.
        nuevo_block["estado"] = nuevo_estado
        nuevo_block["fecha_inicio_estado"] = trama_fecha
        if nuevo_estado == "critico":
            nuevo_block["fecha_ultimo_critico"] = trama_fecha
        else:
            nuevo_block["fecha_ultimo_normal"] = trama_fecha

    return {"compress_coil_1": nuevo_block}


def compute_setpoint_updates(
    field: str,
    new_value: Any,
    trama_fecha: datetime,
    existing: dict,
) -> dict:
    """
    Calcula la actualización de un campo setpoint con historial rotante.

    Estructura en MongoDB para cada campo:
        {
          "valor":    <número>,
          "fecha":    <datetime>,
          "anterior": {
              "valor": <número>,
              "fecha":  <datetime>
          } | None
        }

    Reglas:
      - Si es error de sensor → skip (no sobreescribir con basura).
      - Si no existe registro previo → crear con anterior=None.
      - Si el valor no cambió → no tocar (mantener la fecha original de cuando cambió).
      - Si cambió → rotar: actual → anterior, nuevo → actual.
    """
    if _is_sensor_error(new_value):
        return {}  # Valor de error, ignorar

    current_block: dict | None = existing.get(field)

    if current_block is None:
        # Primera vez que vemos este setpoint.
        return {
            field: {
                "valor": new_value,
                "fecha": trama_fecha,
                "anterior": None,
            }
        }

    current_val = current_block.get("valor")

    if current_val == new_value:
        return {}  # Sin cambio, no actualizar

    # Valor cambió: rotar historial (máx. 2 entradas: actual + anterior).
    new_block = {
        "valor": new_value,
        "fecha": trama_fecha,
        "anterior": {
            "valor": current_val,
            "fecha": current_block.get("fecha"),
        },
    }
    return {field: new_block}


# ---------------------------------------------------------------------------
# Función principal de procesamiento
# ---------------------------------------------------------------------------

def build_state_updates(trama: dict, existing: dict) -> dict:
    """
    Dado el JSON de la trama y el documento actual de General_dispositivos,
    retorna un dict listo para usar en $set de MongoDB.

    No realiza I/O. Puede testearse de forma unitaria sin base de datos.
    """
    trama_fecha = _parse_fecha(trama.get("fecha"))
    if trama_fecha is None:
        trama_fecha = datetime.now(timezone.utc)

    updates: dict = {}

    # --- Power state ---
    raw_power = trama.get("power_state")
    if raw_power is not None and not _is_sensor_error(raw_power):
        power_updates = compute_power_updates(
            new_state=int(raw_power),
            trama_fecha=trama_fecha,
            existing=existing,
        )
        updates.update(power_updates)

    # --- Fresh air exchange mode (0 / 1 / 2) ---
    raw_fa = trama.get("fresh_air_ex_mode")
    if raw_fa is not None and not _is_sensor_error(raw_fa):
        fa_updates = compute_fresh_air_updates(
            new_mode=int(raw_fa),
            trama_fecha=trama_fecha,
            existing=existing,
        )
        updates.update(fa_updates)

    # --- Alarmas activas con fecha de inicio por slot ---
    alarm_updates = compute_alarm_updates(trama, trama_fecha, existing)
    updates.update(alarm_updates)

    # --- Compresor: estado normal / crítico por umbral de temperatura ---
    raw_cc = trama.get("compress_coil_1")
    if raw_cc is not None and not _is_sensor_error(raw_cc):
        cc_updates = compute_compress_coil_updates(
            valor=float(raw_cc),
            trama_fecha=trama_fecha,
            existing=existing,
        )
        updates.update(cc_updates)

    # --- Setpoints con historial rotante ---
    for field in SETPOINT_FIELDS:
        new_val = trama.get(field)
        if new_val is not None:
            field_updates = compute_setpoint_updates(
                field=field,
                new_value=new_val,
                trama_fecha=trama_fecha,
                existing=existing,
            )
            updates.update(field_updates)

    return updates


# ---------------------------------------------------------------------------
# Integración con MongoDB
# ---------------------------------------------------------------------------

async def apply_state_updates(
    col: Collection,
    imei: str,
    trama: dict,
) -> dict:
    """
    Consulta el estado previo, calcula cambios y aplica un upsert atómico.

    Retorna el dict de updates aplicados (vacío si nada cambió).
    Integrar en el pipeline existente de termoking.py antes del
    batch upsert de sensores.
    """
    # 1. Leer estado previo (proyección mínima: sólo campos que necesitamos).
    projection = {
        "ultimo_power_state": 1,
        "ultima_fecha_encendido": 1,
        "ultimo_fecha_apagado": 1,
        "fresh_air_ex_mode": 1,
        "alarmas": 1,
        "compress_coil_1": 1,
        **{f: 1 for f in SETPOINT_FIELDS},
        "_id": 0,
    }
    existing = await col.find_one({"imei": imei}, projection) or {}

    # 2. Calcular qué cambió (lógica pura, sin I/O).
    updates = build_state_updates(trama, existing)

    if not updates:
        return {}

    # 3. Un solo upsert batch.
    #col.update_one(
        #{"imei": imei},
        #{"$set": updates},
        #upsert=True,
    #)
    return updates


# ---------------------------------------------------------------------------
# Ejemplo de estructura resultante en MongoDB
# ---------------------------------------------------------------------------
#
# {
#   "imei": "ZGRUMAD00000001",
#
#   // Compresor — estado y timestamps de transición
#   "compress_coil_1": {
#     "estado":               "critico",
#     "valor_actual":         115.2,
#     "fecha_inicio_estado":  ISODate("2026-04-07T11:00:00Z"),  // cuándo entró en crítico
#     "fecha_ultimo_critico": ISODate("2026-04-07T11:00:00Z"),
#     "fecha_ultimo_normal":  ISODate("2026-04-07T08:00:00Z"),
#   },
#
#   // Alarmas activas con fecha de inicio por slot
#   "alarmas": {
#     "numero_alarma": 2,
#     "activas": [
#       {"slot": "alarma_01", "codigo": 130, "fecha_inicio": ISODate("2026-04-07T08:00:00Z")},
#       {"slot": "alarma_02", "codigo": 45,  "fecha_inicio": ISODate("2026-04-07T10:30:00Z")}
#     ]
#   },
#
#   // Fresh air exchange mode — tracking por modo
#   "fresh_air_ex_mode": {
#     "modo_actual":       1,
#     "fecha_modo_actual": ISODate("2026-04-07T14:47:24.120Z"),
#     "ultimo_modo_0":     ISODate("2026-04-07T08:00:00.000Z"),
#     "ultimo_modo_1":     ISODate("2026-04-07T14:47:24.120Z"),
#     "ultimo_modo_2":     null   // nunca ha estado en modo 2
#   },
#
#   // Power state tracking
#   "ultimo_power_state":    1,
#   "ultima_fecha_encendido": ISODate("2026-04-07T14:47:24.120Z"),
#   "ultimo_fecha_apagado":   ISODate("2026-04-07T08:12:00.000Z"),
#
#   // Setpoints con historial rotante (último cambio + anterior)
#   "set_point": {
#     "valor": 24,
#     "fecha": ISODate("2026-04-07T11:00:00Z"),
#     "anterior": {
#       "valor": 23,
#       "fecha": ISODate("2026-04-06T21:00:00Z")
#     }
#   },
#   "set_point_co2": {
#     "valor": null,       // "E01" → never stored
#     ...
#   },
#   "set_point_o2": { ... },
#   "humidity_set_point": {
#     "valor": 95,
#     "fecha": ISODate("2026-04-07T14:47:24.120Z"),
#     "anterior": null     // aún no ha cambiado desde el primer registro
#   },
#
#   // ... resto de campos de sensores con estructura {valor, fecha, batch_id}
# }
#
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Tests unitarios rápidos (sin base de datos)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    from pprint import pprint

    print("=" * 60)
    print("TEST 1: Primera trama, equipo encendido, set_point=22")
    print("=" * 60)
    trama1 = {
        "power_state": 1,
        "set_point": 22,
        "set_point_co2": "E01",
        "set_point_o2": "E01",
        "humidity_set_point": 95,
        "fecha": {"$date": "2026-04-07T08:00:00.000Z"},
    }
    result1 = build_state_updates(trama1, existing={})
    pprint(result1)

    print()
    print("=" * 60)
    print("TEST 2: Trama 5h después, mismo set_point, sigue encendido")
    print("=" * 60)
    existing2 = {
        "ultimo_power_state": 1,
        "ultima_fecha_encendido": datetime(2026, 4, 7, 8, 0, tzinfo=timezone.utc),
        "set_point": {"valor": 22, "fecha": datetime(2026, 4, 7, 8, 0, tzinfo=timezone.utc), "anterior": None},
        "humidity_set_point": {"valor": 95, "fecha": datetime(2026, 4, 7, 8, 0, tzinfo=timezone.utc), "anterior": None},
    }
    trama2 = {
        "power_state": 1,
        "set_point": 22,          # sin cambio
        "humidity_set_point": 95, # sin cambio
        "fecha": {"$date": "2026-04-07T13:00:00.000Z"},
    }
    result2 = build_state_updates(trama2, existing=existing2)
    print("Updates (esperado vacío):", result2)

    print()
    print("=" * 60)
    print("TEST 3: set_point cambia a 23 (15h→10h antes)")
    print("=" * 60)
    trama3 = {
        "power_state": 1,
        "set_point": 23,          # cambio!
        "humidity_set_point": 95,
        "fecha": {"$date": "2026-04-07T14:00:00.000Z"},
    }
    result3 = build_state_updates(trama3, existing=existing2)
    pprint(result3)

    print()
    print("=" * 60)
    print("TEST 4: set_point cambia a 24, equipo se apaga")
    print("=" * 60)
    existing4 = {
        "ultimo_power_state": 1,
        "ultima_fecha_encendido": datetime(2026, 4, 7, 8, 0, tzinfo=timezone.utc),
        "set_point": {
            "valor": 23,
            "fecha": datetime(2026, 4, 7, 14, 0, tzinfo=timezone.utc),
            "anterior": {"valor": 22, "fecha": datetime(2026, 4, 7, 8, 0, tzinfo=timezone.utc)},
        },
    }
    trama4 = {
        "power_state": 0,   # se apagó!
        "set_point": 24,    # nuevo setpoint antes de apagarse
        "fecha": {"$date": "2026-04-07T17:00:00.000Z"},
    }
    result4 = build_state_updates(trama4, existing=existing4)
    pprint(result4)
    print()
    print("=" * 60)
    print("TEST 5: Primera trama con fresh_air_ex_mode=0")
    print("=" * 60)
    trama5 = {
        "power_state": 1,
        "fresh_air_ex_mode": 0,
        "set_point": 22,
        "fecha": {"$date": "2026-04-07T08:00:00.000Z"},
    }
    result5 = build_state_updates(trama5, existing={})
    pprint(result5)

    print()
    print("=" * 60)
    print("TEST 6: Modo cambia 0→1 (activación manual)")
    print("=" * 60)
    existing6 = {
        "ultimo_power_state": 1,
        "fresh_air_ex_mode": {
            "modo_actual": 0,
            "fecha_modo_actual": datetime(2026, 4, 7, 8, 0, tzinfo=timezone.utc),
            "ultimo_modo_0": datetime(2026, 4, 7, 8, 0, tzinfo=timezone.utc),
            "ultimo_modo_1": None,
            "ultimo_modo_2": None,
        },
    }
    trama6 = {
        "power_state": 1,
        "fresh_air_ex_mode": 1,
        "fecha": {"$date": "2026-04-07T10:30:00.000Z"},
    }
    result6 = build_state_updates(trama6, existing=existing6)
    pprint(result6)

    print()
    print("=" * 60)
    print("TEST 7: Modo sin cambio (sigue en 1) → esperado vacío para fresh_air")
    print("=" * 60)
    existing7 = {
        "ultimo_power_state": 1,
        "fresh_air_ex_mode": {
            "modo_actual": 1,
            "fecha_modo_actual": datetime(2026, 4, 7, 10, 30, tzinfo=timezone.utc),
            "ultimo_modo_0": datetime(2026, 4, 7, 8, 0, tzinfo=timezone.utc),
            "ultimo_modo_1": datetime(2026, 4, 7, 10, 30, tzinfo=timezone.utc),
            "ultimo_modo_2": None,
        },
    }
    trama7 = {
        "power_state": 1,
        "fresh_air_ex_mode": 1,
        "fecha": {"$date": "2026-04-07T12:00:00.000Z"},
    }
    result7 = build_state_updates(trama7, existing=existing7)
    print("Updates (sin cambio fresh_air):", result7)

    print()
    print("=" * 60)
    print("TEST 8: Modo cambia 1→2 (automático), preserva fechas anteriores")
    print("=" * 60)
    trama8 = {
        "power_state": 1,
        "fresh_air_ex_mode": 2,
        "fecha": {"$date": "2026-04-07T15:00:00.000Z"},
    }
    result8 = build_state_updates(trama8, existing=existing7)
    pprint(result8)
    print()
    print("ultimo_modo_0 y ultimo_modo_1 preservados, ultimo_modo_2 actualizado.")

    # =========================================================
    # TESTS DE ALARMAS
    # =========================================================

    print()
    print("=" * 60)
    print("TEST 9: Primera trama sin alarmas (numero_alarma=0)")
    print("=" * 60)
    trama9 = {
        "numero_alarma": 0,
        "alarma_01": -1, "alarma_02": -1,
        "fecha": {"$date": "2026-04-07T08:00:00.000Z"},
    }
    result9 = build_state_updates(trama9, existing={})
    pprint(result9)

    print()
    print("=" * 60)
    print("TEST 10: Aparece 1 alarma (numero_alarma=1, alarma_01=130)")
    print("=" * 60)
    existing10 = {
        "alarmas": {"numero_alarma": 0, "activas": []},
    }
    trama10 = {
        "numero_alarma": 1,
        "alarma_01": 130,
        "alarma_02": None,
        "fecha": {"$date": "2026-04-07T09:00:00.000Z"},
    }
    result10 = build_state_updates(trama10, existing=existing10)
    pprint(result10)

    print()
    print("=" * 60)
    print("TEST 11: Misma alarma en siguiente trama → fecha_inicio se preserva")
    print("=" * 60)
    existing11 = {
        "alarmas": {
            "numero_alarma": 1,
            "activas": [
                {"slot": "alarma_01", "codigo": 130,
                 "fecha_inicio": datetime(2026, 4, 7, 9, 0, tzinfo=timezone.utc)},
            ],
        },
    }
    trama11 = {
        "numero_alarma": 1,
        "alarma_01": 130,   # misma alarma
        "fecha": {"$date": "2026-04-07T09:30:00.000Z"},
    }
    result11 = build_state_updates(trama11, existing=existing11)
    print("Updates (esperado vacío para alarmas):", result11)

    print()
    print("=" * 60)
    print("TEST 12: Se suma segunda alarma (numero_alarma=2)")
    print("=" * 60)
    trama12 = {
        "numero_alarma": 2,
        "alarma_01": 130,   # ya existía → preservar fecha_inicio
        "alarma_02": 45,    # nueva
        "fecha": {"$date": "2026-04-07T10:30:00.000Z"},
    }
    result12 = build_state_updates(trama12, existing=existing11)
    pprint(result12)
    print()
    print("alarma_01 conserva fecha 09:00, alarma_02 registra 10:30.")

    print()
    print("=" * 60)
    print("TEST 13: alarma_01 cambia de código (misma posición, nueva alarma)")
    print("=" * 60)
    existing13 = {
        "alarmas": {
            "numero_alarma": 2,
            "activas": [
                {"slot": "alarma_01", "codigo": 130,
                 "fecha_inicio": datetime(2026, 4, 7, 9, 0, tzinfo=timezone.utc)},
                {"slot": "alarma_02", "codigo": 45,
                 "fecha_inicio": datetime(2026, 4, 7, 10, 30, tzinfo=timezone.utc)},
            ],
        },
    }
    trama13 = {
        "numero_alarma": 2,
        "alarma_01": 200,   # código distinto → nueva fecha_inicio
        "alarma_02": 45,    # mismo → preservar
        "fecha": {"$date": "2026-04-07T12:00:00.000Z"},
    }
    result13 = build_state_updates(trama13, existing=existing13)
    pprint(result13)
    print()
    print("alarma_01 nueva fecha 12:00, alarma_02 conserva fecha 10:30.")

    print()
    print("=" * 60)
    print("TEST 14: Alarmas se limpian (numero_alarma=null → 0)")
    print("=" * 60)
    trama14 = {
        "numero_alarma": None,
        "alarma_01": -1, "alarma_02": -1,
        "fecha": {"$date": "2026-04-07T14:00:00.000Z"},
    }
    result14 = build_state_updates(trama14, existing=existing13)
    pprint(result14)
    print("Lista activas vacía, numero_alarma=0.")

    # =========================================================
    # TESTS DE COMPRESOR
    # =========================================================

    print()
    print("=" * 60)
    print("TEST 15: Primera trama, compresor normal (63.3 °C)")
    print("=" * 60)
    trama15 = {
        "compress_coil_1": 63.3,
        "fecha": {"$date": "2026-04-07T08:00:00.000Z"},
    }
    result15 = build_state_updates(trama15, existing={})
    pprint(result15)

    print()
    print("=" * 60)
    print("TEST 16: Mismo valor, sin cambio → vacío")
    print("=" * 60)
    existing16 = {
        "compress_coil_1": {
            "estado": "normal",
            "valor_actual": 63.3,
            "fecha_inicio_estado": datetime(2026, 4, 7, 8, 0, tzinfo=timezone.utc),
            "fecha_ultimo_critico": None,
            "fecha_ultimo_normal":  datetime(2026, 4, 7, 8, 0, tzinfo=timezone.utc),
        }
    }
    trama16 = {
        "compress_coil_1": 63.3,
        "fecha": {"$date": "2026-04-07T09:00:00.000Z"},
    }
    result16 = build_state_updates(trama16, existing=existing16)
    print("Updates (esperado vacío):", result16)

    print()
    print("=" * 60)
    print("TEST 17: Valor sube pero sigue normal (95.0 °C) → solo valor_actual")
    print("=" * 60)
    trama17 = {
        "compress_coil_1": 95.0,
        "fecha": {"$date": "2026-04-07T10:00:00.000Z"},
    }
    result17 = build_state_updates(trama17, existing=existing16)
    pprint(result17)

    print()
    print("=" * 60)
    print("TEST 18: Supera umbral → transición a CRÍTICO (115.2 °C)")
    print("=" * 60)
    existing18 = {
        "compress_coil_1": {
            "estado": "normal",
            "valor_actual": 95.0,
            "fecha_inicio_estado": datetime(2026, 4, 7, 8, 0, tzinfo=timezone.utc),
            "fecha_ultimo_critico": None,
            "fecha_ultimo_normal":  datetime(2026, 4, 7, 8, 0, tzinfo=timezone.utc),
        }
    }
    trama18 = {
        "compress_coil_1": 115.2,
        "fecha": {"$date": "2026-04-07T11:00:00.000Z"},
    }
    result18 = build_state_updates(trama18, existing=existing18)
    pprint(result18)

    print()
    print("=" * 60)
    print("TEST 19: Sigue crítico, valor fluctúa (120.5 °C) → solo valor_actual")
    print("=" * 60)
    existing19 = {
        "compress_coil_1": {
            "estado": "critico",
            "valor_actual": 115.2,
            "fecha_inicio_estado": datetime(2026, 4, 7, 11, 0, tzinfo=timezone.utc),
            "fecha_ultimo_critico": datetime(2026, 4, 7, 11, 0, tzinfo=timezone.utc),
            "fecha_ultimo_normal":  datetime(2026, 4, 7, 8, 0, tzinfo=timezone.utc),
        }
    }
    trama19 = {
        "compress_coil_1": 120.5,
        "fecha": {"$date": "2026-04-07T11:30:00.000Z"},
    }
    result19 = build_state_updates(trama19, existing=existing19)
    pprint(result19)

    print()
    print("=" * 60)
    print("TEST 20: Baja del umbral → transición a NORMAL (88.0 °C)")
    print("=" * 60)
    trama20 = {
        "compress_coil_1": 88.0,
        "fecha": {"$date": "2026-04-07T13:00:00.000Z"},
    }
    result20 = build_state_updates(trama20, existing=existing19)
    pprint(result20)
    print()
    print("fecha_inicio_estado y fecha_ultimo_normal actualizadas.")
    print("fecha_ultimo_critico preservada (11:00).")