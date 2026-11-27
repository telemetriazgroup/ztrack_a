"""
Registro de ejecutores de jobs pesados.

El HTTP :9051 solo encola; el contenedor apiok_worker reclama y ejecuta aquí.
Así el event loop de uvicorn no se bloquea con Procesar_Trama / Driscoll / etc.
"""
from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict, Optional

Runner = Callable[[str, dict], Awaitable[Any]]

_RUNNERS: Dict[str, Runner] = {}


def register(tipo: str):
    def deco(fn: Runner):
        _RUNNERS[tipo] = fn
        return fn
    return deco


def get_runner(tipo: str) -> Optional[Runner]:
    if not _RUNNERS:
        _ensure_registered()
    return _RUNNERS.get(tipo)


def known_tipos() -> list[str]:
    if not _RUNNERS:
        _ensure_registered()
    return sorted(_RUNNERS.keys())


def _ensure_registered() -> None:
    """Import lazy para no cargar termoking.py al importar app HTTP si no hace falta."""

    @register("termoking_decode")
    async def _tk_decode(job_id: str, meta: dict) -> Any:
        from apiok.functions.termoking import Procesar_Trama
        return await Procesar_Trama(limite=int(meta.get("limite") or 500))

    @register("termoking_pre")
    async def _tk_pre(job_id: str, meta: dict) -> Any:
        from apiok.functions.termoking import procesar_data_termoking
        return await procesar_data_termoking()

    @register("tunel_decode")
    async def _tu_decode(job_id: str, meta: dict) -> Any:
        from apiok.functions.tunel import Procesar_Trama
        return await Procesar_Trama(limite=int(meta.get("limite") or 500))

    @register("tunel_pre")
    async def _tu_pre(job_id: str, meta: dict) -> Any:
        from apiok.functions.tunel import procesar_data_termoking
        return await procesar_data_termoking()

    @register("driscoll")
    async def _driscoll(job_id: str, meta: dict) -> Any:
        from apiok.functions.termoking import procesar_driscoll_tunel
        from apiok.models.termoking import ResponseModel
        data = await procesar_driscoll_tunel(limite=int(meta.get("limite") or 500))
        return ResponseModel(data, "Procesamiento Driscoll completado.")

    @register("proyecto_dr")
    async def _proyecto_dr(job_id: str, meta: dict) -> Any:
        from apiok.functions.termoking import procesar_proyecto_dr
        from apiok.models.termoking import ResponseModel
        data = await procesar_proyecto_dr(limite=int(meta.get("limite") or 500))
        return ResponseModel(data, "Procesamiento PROYECTO_DR completado.")

    @register("starcool_decode")
    async def _starcool(job_id: str, meta: dict) -> Any:
        from apiok.functions.starcool import Procesar_Trama_Starcool
        return await Procesar_Trama_Starcool(meta or {})

    @register("madurador_pre")
    async def _mad_pre(job_id: str, meta: dict) -> Any:
        from apiok.functions.madurador import Procesar_Madurador_Miami
        return await Procesar_Madurador_Miami()

    @register("madurador_pre_tk")
    async def _mad_tk(job_id: str, meta: dict) -> Any:
        from apiok.functions.madurador import Procesar_Madurador_Miami_tk
        return await Procesar_Madurador_Miami_tk()

    @register("madurador_pre_ok")
    async def _mad_ok(job_id: str, meta: dict) -> Any:
        from apiok.functions.madurador import Procesar_Madurador_Miami_ok
        return await Procesar_Madurador_Miami_ok()
