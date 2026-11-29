"""Serialización JSON-safe para documentos Mongo (ObjectId, datetime, anidados)."""
from __future__ import annotations

from datetime import datetime
from typing import Any

try:
    from bson import ObjectId
except Exception:  # pragma: no cover
    ObjectId = type("ObjectId", (), {})  # type: ignore


def json_safe(data: Any) -> Any:
    if isinstance(data, dict):
        out = {}
        for k, v in data.items():
            if k == "_id":
                out["id"] = str(v)
                continue
            out[k] = json_safe(v)
        return out
    if isinstance(data, list):
        return [json_safe(x) for x in data]
    if isinstance(data, ObjectId):
        return str(data)
    if isinstance(data, datetime):
        return data.isoformat()
    return data
