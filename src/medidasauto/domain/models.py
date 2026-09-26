"""Core Pydantic models shared across the extraction and postprocessing pipeline.

Two layers of data live here:

* ``OrderLine`` / ``ExtractionResult`` — the *raw* structured output the LLM
  returns. Numbers and units are kept exactly as written by the customer;
  no unit conversion happens at this layer.
* ``ProductionRow`` / ``Aviso`` — the *normalized* result after deterministic
  postprocessing (see ``extraction/postprocess.py``), ready for review,
  export and storage.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from medidasauto.domain.numbers_es import NumeroInvalidoError, parse_spanish_number

Unidad = Literal["mm", "cm", "m"]
TipoMedida = Literal["hueco", "tela", "total"]
Accionamiento = Literal["manual", "motor", "otro"]
LadoMando = Literal["izquierda", "derecha"]
PerspectivaLado = Literal["desde_dentro", "desde_fuera"]
NivelAviso = Literal["error", "advertencia", "info"]


class ProductType(StrEnum):
    """The four product families this workshop segment produces, plus a catch-all."""

    TOLDO = "TOLDO"
    PERSIANA = "PERSIANA"
    ESTOR = "ESTOR"
    MOSQUITERA = "MOSQUITERA"
    OTRO = "OTRO"


class OrderLine(BaseModel):
    """One product variant extracted from one customer message, as the LLM sees it.

    A single message can produce many lines (different products, colors, or
    locations); ``cantidad`` absorbs repeated identical variants instead of
    duplicating lines.
    """

    model_config = {"extra": "forbid"}

    id_mensaje: str = Field(description="Stable message id within the batch.")
    num_linea: int = Field(ge=1, description="1-based line number within the message.")
    tipo_producto: ProductType
    subtipo: str | None = Field(default=None)
    cantidad: int = Field(default=1, ge=1)

    ancho_valor: float | None = Field(default=None)
    ancho_unidad: Unidad | None = Field(default=None)
    alto_valor: float | None = Field(default=None)
    alto_unidad: Unidad | None = Field(default=None)
    salida_valor: float | None = Field(default=None)
    salida_unidad: Unidad | None = Field(default=None)

    @field_validator("ancho_valor", "alto_valor", "salida_valor", mode="before")
    @classmethod
    def _parse_valor_es(cls, value: object) -> float | None:
        """Defensively parse Spanish-formatted numbers if the LLM returns a string.

        The prompt instructs the model to always return a plain float, but
        some providers occasionally echo the original string (e.g. "3,5")
        despite the JSON schema. Falling back to our own parser here keeps
        the pipeline robust instead of failing the whole batch.
        """
        if isinstance(value, str):
            try:
                return parse_spanish_number(value).valor
            except NumeroInvalidoError as exc:
                raise ValueError(str(exc)) from exc
        return value  # type: ignore[return-value]

    tipo_medida: TipoMedida | None = Field(default=None)

    color_tejido: str | None = Field(default=None)
    color_estructura: str | None = Field(default=None)

    accionamiento: Accionamiento | None = Field(default=None)
    lado_mando: LadoMando | None = Field(default=None)
    perspectiva_lado: PerspectivaLado | None = Field(default=None)

    instalacion: str | None = Field(default=None)
    extras: list[str] = Field(default_factory=list)
    ubicacion: str | None = Field(default=None)
    observaciones: str | None = Field(default=None)

    cita_original: str = Field(description="Verbatim excerpt this line was extracted from.")
    campos_inferidos: list[str] = Field(default_factory=list)
    avisos_modelo: list[str] = Field(default_factory=list)

    @field_validator("cita_original")
    @classmethod
    def _cita_no_vacia(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("cita_original no puede estar vacía")
        return value


class MensajeSinPedido(BaseModel):
    """A message that carried no extractable order (e.g. a pure price question)."""

    model_config = {"extra": "forbid"}

    id_mensaje: str
    motivo: str


class ExtractionResult(BaseModel):
    """The full structured response for one batch of customer messages."""

    model_config = {"extra": "forbid"}

    lineas: list[OrderLine] = Field(default_factory=list)
    mensajes_sin_pedido: list[MensajeSinPedido] = Field(default_factory=list)


class Aviso(BaseModel):
    """A single warning/info/error note attached to a ProductionRow."""

    nivel: NivelAviso
    campo: str
    mensaje: str


class ProductionRow(BaseModel):
    """One normalized, review-ready production line (after postprocessing)."""

    id_mensaje: str
    num_linea: int
    tipo_producto: ProductType
    subtipo: str | None = None
    cantidad: int = 1

    ancho_mm: int | None = None
    alto_mm: int | None = None
    salida_mm: int | None = None
    tipo_medida: TipoMedida | None = None

    color_tejido: str | None = None
    color_tejido_original: str | None = None
    color_estructura: str | None = None
    color_estructura_original: str | None = None

    accionamiento: Accionamiento | None = None
    lado_mando: LadoMando | None = None
    perspectiva_lado: PerspectivaLado | None = None

    instalacion: str | None = None
    extras: list[str] = Field(default_factory=list)
    ubicacion: str | None = None
    observaciones: str | None = None

    cita_original: str = ""
    campos_inferidos: list[str] = Field(default_factory=list)
    avisos: list[Aviso] = Field(default_factory=list)

    def tiene_errores(self) -> bool:
        return any(a.nivel == "error" for a in self.avisos)

    def tiene_advertencias(self) -> bool:
        return any(a.nivel == "advertencia" for a in self.avisos)
