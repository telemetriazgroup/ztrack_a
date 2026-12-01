"""Parseo robusto del body de telemetría (Datos / Generador / etc.).

- Acepta JSON aunque el Content-Type venga mal o vacío (dispositivos legacy).
- Rechaza reintentos que reenvían un error API anterior como body
  (p.ej. {"error":"Endpoint no encontrado"} o {"detail":[...]} sin campo i).
"""
from __future__ import annotations

import json
from typing import Type, TypeVar

from fastapi import HTTPException, Request
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


def _looks_like_error_echo(data: object) -> bool:
    if not isinstance(data, dict):
        return False
    if data.get("i"):
        return False
    return "error" in data or "detail" in data


async def parse_telemetry_body(request: Request, schema_cls: Type[T]) -> T:
    raw = await request.body()
    if not raw or not raw.strip():
        raise HTTPException(status_code=422, detail="empty_body")

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=422, detail=f"invalid_json: {e}") from e

    if _looks_like_error_echo(data):
        raise HTTPException(
            status_code=422,
            detail=(
                "ignored_error_echo: el body parece un error API previo, "
                "no telemetría (falta campo i)"
            ),
        )

    try:
        return schema_cls.model_validate(data)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=json.loads(e.json())) from e
