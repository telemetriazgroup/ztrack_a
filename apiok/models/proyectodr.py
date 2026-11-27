from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class ProyectoDrConfigSchema(BaseModel):
    tz_offset: int = Field(default=-7, ge=-12, le=14, description="Zona horaria de visualización (GMT)")
    temp_unit: Literal["F", "C"] = Field(default="F", description="Unidad de temperatura en la UI")
    lang: Literal["es", "en"] = Field(default="es", description="Idioma de la interfaz")
    device_tz_offset: Optional[int] = Field(
        default=None,
        ge=-12,
        le=14,
        description="GMT detectado en el dispositivo al ingresar (referencia)",
    )


class ProyectoDrConfigResponse(BaseModel):
    modulo: str
    tz_offset: int
    temp_unit: str
    lang: str
    api_data_tz_offset: int = -5
    updated_at: Optional[str] = None


class ProyectoDrPlanImageSchema(BaseModel):
    mime: str = Field(default="image/png", max_length=64)
    data_base64: str = Field(description="Imagen del plano (base64, máx. ~2.5 MB decodificado)")


class ProyectoDrLayoutSchema(BaseModel):
    assignments: Dict[str, str] = Field(
        description="Mapa slot_id → dispositivo (TUNEL111, AREA111, etc.)",
    )
    zone_labels: Optional[Dict[str, str]] = Field(
        default=None,
        description="Nombres personalizados por sector (pretunel, tunnel, area, loading)",
    )
    plan_proportions: Optional[Dict[str, float]] = Field(
        default=None,
        description="Proporciones del plano (pretunel_col, tunnel_col, right_col, pretunel_min_px)",
    )
    plan_image: Optional[ProyectoDrPlanImageSchema] = Field(
        default=None,
        description="Imagen opcional del plano de planta (persistida con el layout)",
    )
    clear_plan_image: bool = Field(
        default=False,
        description="Si true, elimina la imagen guardada del plano",
    )


class ProyectoDrReporteMasivoSchema(BaseModel):
    dispositivos: List[str] = Field(min_length=1)
    meses: List[str] = Field(min_length=1, description="Lista YYYY-MM")
    tz_offset: int = Field(default=-5, ge=-12, le=14)
    temp_unit: Literal["F", "C"] = Field(default="F")
    lang: Literal["es", "en"] = Field(default="es")
    incluir_plano_guardado: bool = Field(default=True)
    plan_image_base64: Optional[str] = Field(default=None, description="Plano opcional solo para este ZIP")
    plan_image_mime: Optional[str] = Field(default=None, max_length=64)

    @field_validator("meses")
    @classmethod
    def validar_meses(cls, v: List[str]) -> List[str]:
        import re

        pat = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
        for m in v:
            if not pat.match(str(m).strip()):
                raise ValueError(f"Mes inválido: {m} (use YYYY-MM)")
        return [str(m).strip() for m in v]
