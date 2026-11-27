"""
Catálogo de ayuda para UI financiera (módulo proyecto) y persistencia de opciones de informe.
"""
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from apiok.database import collection

token_proyecto_collection = collection("token_proyecto")
log_general_collection = collection("log_general")
config_reporte_collection = collection("config_reporte_proyecto")


def catalogo_financiero_interactivo() -> Dict[str, Any]:
    """
    Textos amplios para pantallas interactivas: qué significa cada sector y parámetro.
    El front puede usar `ui.destacar`, `ui.tamano_texto_sugerido` y `parametros[].ayuda_larga`.
    """
    return {
        "version": 1,
        "ui": {
            "titulo": "Guía de uso — módulo financiero por sectores",
            "subtitulo": "Lea cada bloque antes de cargar montos; mejora la calidad del reporte y evita errores de interpretación.",
            "tamano_texto_sugerido": {
                "titulo_sector": "1.35rem",
                "parametro_valor": "1.5rem",
                "ayuda_larga": "1.05rem",
            },
        },
        "sectores": [
            {
                "id": "ingresos_operativos",
                "titulo": "Ingresos operativos",
                "resumen": "Ventas o cobros directamente ligados al servicio o producto del proyecto.",
                "ayuda_larga": "Incluya aquí todo lo que ingresa por la operación normal (sin ventas de activos ni préstamos). Si mezcla conceptos, el flujo y el margen se distorsionan.",
                "parametros": [
                    {
                        "clave": "monto_mensual_estimado",
                        "etiqueta": "Ingreso mensual estimado",
                        "ayuda_larga": "Promedio mensual esperado según contratos o histórico corto. Úselo como base para escenarios, no como cierre contable.",
                        "destacar": True,
                    },
                    {
                        "clave": "variacion_porcentual",
                        "etiqueta": "Variación % vs mes anterior",
                        "ayuda_larga": "Mide tendencia. Valores extremos sugieren revisar estacionalidad o datos mal cargados.",
                        "destacar": False,
                    },
                ],
            },
            {
                "id": "alquiler_y_ocupacion",
                "titulo": "Alquiler y ocupación",
                "resumen": "Canon de uso de espacio, bodegas, equipos en comodato u otros arrendamientos operativos.",
                "ayuda_larga": "Separe alquiler puro de otros gastos fijos (seguros, mantenimiento) para ver carga real de ocupación.",
                "parametros": [
                    {
                        "clave": "meses_alquiler",
                        "etiqueta": "Meses de alquiler en el periodo",
                        "ayuda_larga": "Cantidad de meses completos o proporcionales que cubre el reporte (p. ej. 3 si el informe es trimestral). En informes PDF puede mostrarse como columna o nota al pie.",
                        "destacar": True,
                    },
                    {
                        "clave": "canon_mensual",
                        "etiqueta": "Canon mensual (sin IGV o según política)",
                        "ayuda_larga": "Monto recurrente del contrato. Si el contrato es anual prorratee a mes. Coherente con la opción «Incluir IGV» del reporte.",
                        "destacar": True,
                    },
                    {
                        "clave": "deposito_garantia",
                        "etiqueta": "Depósito en garantía (referencia)",
                        "ayuda_larga": "No es gasto del periodo; sirve solo como recordatorio de caja o riesgo.",
                        "destacar": False,
                    },
                ],
            },
            {
                "id": "impuestos_y_igv",
                "titulo": "Impuestos e IGV",
                "resumen": "Tratamiento fiscal de líneas del reporte.",
                "ayuda_larga": "Si activa «Incluir IGV», los importes mostrarán o sumarán IGV según la plantilla. Si desactiva, trabaje todo en valores netos o exonerados de forma consistente.",
                "parametros": [
                    {
                        "clave": "incluir_igv",
                        "etiqueta": "Incluir IGV en totales del reporte",
                        "ayuda_larga": "IGV peruano (18%). Activado: totales y subtotales reflejan IGV cuando la plantilla lo aplica. Desactivado: útil para comparar con montos netos o exportaciones.",
                        "destacar": True,
                    },
                    {
                        "clave": "tasa_igv_referencia",
                        "etiqueta": "Tasa IGV de referencia",
                        "ayuda_larga": "Informativo (p. ej. 0.18). El cálculo final depende de la plantilla y del maestro de productos/servicios.",
                        "destacar": False,
                    },
                ],
            },
            {
                "id": "costos_directos",
                "titulo": "Costos directos",
                "resumen": "Gastos claramente atribuibles a la operación del proyecto.",
                "ayuda_larga": "Materiales, mano de obra directa, fletes específicos. No incluya administración general aquí.",
                "parametros": [
                    {
                        "clave": "costo_variable_unitario",
                        "etiqueta": "Costo variable por unidad",
                        "ayuda_larga": "Sirve para simular margen. Debe alinearse con la unidad de medida del ingreso (kg, viaje, hora, etc.).",
                        "destacar": True,
                    },
                ],
            },
            {
                "id": "reporte_pdf",
                "titulo": "Personalización del reporte impreso / PDF",
                "resumen": "Elementos visuales y legales del documento.",
                "ayuda_larga": "Logo y pie de página refuerzan marca y datos de contacto. Los meses de alquiler pueden mostrarse como tabla o texto según la plantilla.",
                "parametros": [
                    {
                        "clave": "logo_url",
                        "etiqueta": "URL del logo",
                        "ayuda_larga": "Enlace HTTPS a imagen (PNG/SVG recomendado). El generador de PDF escalará al ancho del encabezado.",
                        "destacar": True,
                    },
                    {
                        "clave": "pie_pagina",
                        "etiqueta": "Pie de página",
                        "ayuda_larga": "Texto legal, RUC, dirección o disclaimer. Aparece al final de cada página si la plantilla lo soporta.",
                        "destacar": True,
                    },
                    {
                        "clave": "mostrar_meses_alquiler",
                        "etiqueta": "Mostrar meses de alquiler en el reporte",
                        "ayuda_larga": "Si está activo, el informe detalla o resume los meses de canon considerados en el periodo.",
                        "destacar": True,
                    },
                ],
            },
        ],
        "reporte": {
            "opciones_configurables": [
                "logo_url",
                "pie_pagina",
                "incluir_igv",
                "mostrar_meses_alquiler",
            ],
            "nota_implementacion": "Guarde la configuración con POST /Proyecto/config-reporte; el cliente PDF debe leer estos campos junto con los datos numéricos.",
        },
    }


def _procesar_log(evento: str, usuario: Any, campo: Any) -> dict:
    mensaje2 = f"{evento} : {campo} , hecho por : {usuario}"
    return {"evento": mensaje2, "fecha": datetime.now()}


async def _token_valido(token_proyecto: str, id_usuario: int) -> Optional[dict]:
    doc = await token_proyecto_collection.find_one(
        {"token_proyecto": token_proyecto, "estado_token": 1, "usuario_id": id_usuario},
        {"_id": 0},
    )
    if not doc or doc.get("fecha_fin", datetime.min) <= datetime.now():
        return None
    return doc


async def _extender_token(token_proyecto: str, id_usuario: int) -> None:
    doc = await _token_valido(token_proyecto, id_usuario)
    if not doc:
        return
    tiempo = doc["fecha_fin"] + timedelta(minutes=30) if id_usuario == 1 else datetime.now() + timedelta(minutes=30)
    await token_proyecto_collection.update_one(
        {"token_proyecto": token_proyecto, "estado_token": 1},
        {"$set": {"fecha_fin": tiempo}},
    )


async def guardar_config_reporte_proyecto(data: dict) -> Any:
    """Persiste opciones de informe por usuario y opcionalmente por id_pre_proyecto (0 = general)."""
    token = data.get("token_proyecto")
    uid = data.get("id_usuario")
    if not token or uid is None:
        return "TOKEN/USER"
    if not await _token_valido(token, int(uid)):
        return "TOKEN_INVALIDO"

    id_pre = int(data.get("id_pre_proyecto") or 0)
    ahora = datetime.now()
    filtro = {"id_usuario": int(uid), "id_pre_proyecto": id_pre}
    set_doc = {
        "logo_url": data.get("logo_url"),
        "pie_pagina": data.get("pie_pagina") or "",
        "incluir_igv": bool(data.get("incluir_igv", True)),
        "mostrar_meses_alquiler": bool(data.get("mostrar_meses_alquiler", True)),
        "updated_at": ahora,
    }
    existente = await config_reporte_collection.find_one(filtro, {"_id": 1})
    if existente:
        await config_reporte_collection.update_one(filtro, {"$set": set_doc})
    else:
        set_doc["created_at"] = ahora
        set_doc["id_usuario"] = int(uid)
        set_doc["id_pre_proyecto"] = id_pre
        await config_reporte_collection.insert_one(set_doc)

    await _extender_token(token, int(uid))
    log = _procesar_log("CONFIG REPORTE PROYECTO", uid, id_pre)
    await log_general_collection.insert_one(log)

    guardado = await config_reporte_collection.find_one(filtro, {"_id": 0})
    return guardado or set_doc


async def obtener_config_reporte_proyecto(data: dict) -> Any:
    token = data.get("token_proyecto")
    uid = data.get("id_usuario")
    if not token or uid is None:
        return "TOKEN/USER"
    if not await _token_valido(token, int(uid)):
        return "TOKEN_INVALIDO"

    id_pre = int(data.get("id_pre_proyecto") or 0)
    doc = await config_reporte_collection.find_one(
        {"id_usuario": int(uid), "id_pre_proyecto": id_pre},
        {"_id": 0},
    )
    await _extender_token(token, int(uid))
    if not doc:
        return {
            "id_usuario": int(uid),
            "id_pre_proyecto": id_pre,
            "logo_url": None,
            "pie_pagina": "",
            "incluir_igv": True,
            "mostrar_meses_alquiler": True,
        }
    return doc


async def aperturar_reportes_en_proyecto(proyecto_data: dict) -> dict:
    """
    Punto de entrada al trabajar con reportes: catálogo explicativo + defaults + config guardada si hay token.
    """
    out: Dict[str, Any] = {
        "catalogo_ui": catalogo_financiero_interactivo(),
        "defaults_reporte": {
            "logo_url": None,
            "pie_pagina": "",
            "incluir_igv": True,
            "mostrar_meses_alquiler": True,
        },
    }
    token = proyecto_data.get("token_proyecto")
    uid = proyecto_data.get("id_usuario")
    if token and uid is not None:
        cfg = await obtener_config_reporte_proyecto(
            {
                "token_proyecto": token,
                "id_usuario": uid,
                "id_pre_proyecto": proyecto_data.get("id_pre_proyecto") or 0,
            }
        )
        if isinstance(cfg, dict) and "TOKEN" not in str(cfg.get("incluir_igv", True)):
            out["config_guardada"] = cfg
    return out
