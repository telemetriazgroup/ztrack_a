from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from apiok.routes.test import router as TestRouter
from apiok.routes.usuarios import router as UsuarioRouter
from apiok.routes.termoking import router as TermoKingRouter
from apiok.routes.tunel import router as TunelRouter
from apiok.routes.datos import router as DatosRouter
from apiok.routes.comando import router as ComandosRouter

from apiok.routes.control import router as ControlRouter
from apiok.routes.madurador import router as MaduradorRouter
from apiok.routes.unidos import router as UnidosRouter
from apiok.routes.driscool import router as DriscoolRouter
from apiok.routes.proyectodr import router as ProyectodrRouter
from apiok.routes.starcool import router as StarcoolRouter
from apiok.routes.jobs_api import router as JobsRouter
from apiok.routes.ops_api import router as OpsRouter

_STATIC_DRISCOOL = Path(__file__).resolve().parent / "static" / "driscool"
_STATIC_PROYECTODR = Path(__file__).resolve().parent / "static" / "proyectodr"
_STATIC_JOBS = Path(__file__).resolve().parent / "static" / "jobs"
_STATIC_OPS = Path(__file__).resolve().parent / "static" / "ops"

app = FastAPI(
    title="ZTRACK API FullRest",
    summary="Modulos de datos bidireccional",
    version="0.0.1",
)

app.add_middleware(
    CORSMiddleware,
    #allow_origins=origins,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
#añadir el conjunto de rutas de notificaciones
app.include_router(TestRouter, tags=["Test"]        , prefix="/Test")
app.include_router(UsuarioRouter, tags=["Usuario"]        , prefix="/Usuario")
app.include_router(TermoKingRouter, tags=["TermoKing"]        , prefix="/TermoKing")
app.include_router(TunelRouter, tags=["Tunel"]        , prefix="/Tunel")
app.include_router(DatosRouter        , tags=["Datos"]        , prefix="/Datos")
app.include_router(ComandosRouter     , tags=["Comandos"]     , prefix="/Comandos")
app.include_router(ControlRouter     , tags=["Control"]     , prefix="/Control")
app.include_router(MaduradorRouter     , tags=["Madurador"]     , prefix="/Madurador")
app.include_router(UnidosRouter     , tags=["Unidos"]     , prefix="/Unidos")
app.include_router(DriscoolRouter    , tags=["Driscool"]   , prefix="/driscool")
app.include_router(ProyectodrRouter  , tags=["ProyectoDR"] , prefix="/proyectodr")
app.include_router(StarcoolRouter    , tags=["Starcool"]   , prefix="/Starcool")
app.include_router(JobsRouter)
app.include_router(OpsRouter)
app.mount(
    "/driscool/static",
    StaticFiles(directory=str(_STATIC_DRISCOOL)),
    name="driscool-static",
)
app.mount(
    "/proyectodr/static",
    StaticFiles(directory=str(_STATIC_PROYECTODR)),
    name="proyectodr-static",
)
if _STATIC_JOBS.is_dir():
    app.mount(
        "/jobs",
        StaticFiles(directory=str(_STATIC_JOBS), html=True),
        name="jobs",
    )
if _STATIC_OPS.is_dir():
    app.mount(
        "/ops",
        StaticFiles(directory=str(_STATIC_OPS), html=True),
        name="ops",
    )


@app.get("/", tags=["Root"])
async def read_root():
    return {
        "message": "ZTRACK APIOK (ex apiztrackok) on :9051",
        "ingest": "disabled — use :9050 for POST telemetry",
        "jobs_monitor": "http://localhost:9051/jobs/",
        "ops_monitor": "http://localhost:9051/ops/",
        "jobs_execution": "apiok_worker container (HTTP stays responsive)",
        "docs": "http://localhost:9051/docs",
        "replaces": "apiztrackok (detener el proyecto original; usar este servicio)",
    }


@app.on_event("startup")
async def _ops_startup():
    from apiok.ops import ensure_indexes, touch_heartbeat

    try:
        await ensure_indexes()
    except Exception as exc:
        print(f"[apiok] ensure_indexes: {exc}", flush=True)
    try:
        await touch_heartbeat("apiok_http", status="ok", detail="startup")
    except Exception:
        pass


@app.get("/health", tags=["Sistema"])
async def health():
    try:
        from apiok.database import client
        await client.admin.command("ping")
        mongo = "ok"
    except Exception as exc:
        mongo = f"error: {exc}"
    try:
        from apiok.ops import touch_heartbeat

        await touch_heartbeat("apiok_http", status="ok" if mongo == "ok" else "degraded")
    except Exception:
        pass
    return {"status": "healthy" if mongo == "ok" else "degraded", "components": {"mongodb": mongo}, "port": 9051}


