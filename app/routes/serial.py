"""Interfaz serial :9050 — monitor de rutas + logs SQLite."""

from __future__ import annotations

import asyncio
import json
import queue
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates

from app import serial_log as slog

router = APIRouter()

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@router.get("/serial", response_class=HTMLResponse, include_in_schema=False)
async def serial_page(request: Request):
    return templates.TemplateResponse(
        "serial.html",
        {"request": request, "title": "Serial ZTRACK_A :9050"},
    )


@router.get("/serial/api/logs")
async def serial_logs(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    path: Optional[str] = None,
    only_errors: bool = False,
):
    rows = slog.query_logs(
        limit=limit,
        offset=offset,
        date_from=date_from,
        date_to=date_to,
        path_contains=path,
        only_errors=only_errors,
    )
    total = slog.count_logs(
        date_from=date_from,
        date_to=date_to,
        path_contains=path,
        only_errors=only_errors,
    )
    return {"total": total, "limit": limit, "offset": offset, "items": rows}


@router.post("/serial/api/clear")
async def serial_clear():
    slog.clear_logs()
    return {"ok": True}


@router.get("/serial/api/stream")
async def serial_stream():
    q: queue.Queue = queue.Queue(maxsize=500)

    def on_event(ev: dict):
        try:
            q.put_nowait(ev)
        except queue.Full:
            try:
                q.get_nowait()
                q.put_nowait(ev)
            except Exception:
                pass

    slog.add_listener(on_event)

    async def gen():
        try:
            yield f"data: {json.dumps({'type': 'hello', 'message': 'serial ztrack_a :9050 conectado'})}\n\n"
            while True:
                try:
                    ev = await asyncio.to_thread(q.get, True, 15)
                    yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
                except queue.Empty:
                    yield f"data: {json.dumps({'type': 'ping'})}\n\n"
        finally:
            slog.remove_listener(on_event)

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
