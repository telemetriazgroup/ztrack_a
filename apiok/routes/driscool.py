from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter()

STATIC_DIR = Path(__file__).resolve().parent.parent / "static" / "driscool"


@router.get("/", include_in_schema=False)
async def driscool_dashboard():
    """Interfaz gráfica Driscoll: live, tabla, gráficas y exportación Excel."""
    return FileResponse(STATIC_DIR / "index.html")
