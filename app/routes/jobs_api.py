"""
Compatibilidad :9050 → jobs viven en :9051 (apiok).

Los procesos pesados y el serial UI están en apiok.
Aquí solo redirigimos para no romper bookmarks.
"""
from fastapi import APIRouter
from fastapi.responses import RedirectResponse

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])

APIOK_JOBS_UI = "http://localhost:9051/jobs/"
APIOK_JOBS_API = "http://localhost:9051/api/jobs/list"


@router.get("")
@router.get("/")
@router.get("/list")
@router.get("/{job_id}")
@router.get("/{job_id}/events")
async def redirect_jobs_to_apiok():
    return RedirectResponse(url=APIOK_JOBS_UI, status_code=307)
