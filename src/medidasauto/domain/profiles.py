"""Company profiles: replace the old "seller" concept with per-workshop config.

A profile says which fields are required per product type (so we only warn
about what that specific workshop actually needs), which sensible-value
ranges apply, and how to lay out the production Excel. Profiles are YAML
files under ``profiles/`` and are validated with Pydantic on load.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, field_validator

from medidasauto.domain.models import ProductType

CampoRequerible = Literal[
    "ancho",
    "alto",
    "salida",
    "color_tejido",
    "color_estructura",
    "accionamiento",
    "lado_mando",
    "subtipo",
    "instalacion",
]

DEFAULT_EXCEL_COLUMNS: tuple[str, ...] = (
    "Pedido",
    "Línea",
    "Producto",
    "Tipo",
    "Cant.",
    "Ancho (mm)",
    "Alto (mm)",
    "Salida (mm)",
    "Tejido/Color",
    "Estructura/Color",
    "Accionamiento",
    "Lado",
    "Instalación",
    "Extras",
    "Observaciones",
    "Avisos",
)

# Sensible fallback ranges (mm) applied when a profile doesn't override them.
DEFAULT_RANGES_MM: dict[ProductType, dict[str, tuple[int, int]]] = {
    ProductType.TOLDO: {"ancho": (1000, 12000), "salida": (500, 4500)},
    ProductType.PERSIANA: {"ancho": (300, 3000), "alto": (300, 3000)},
    ProductType.ESTOR: {"ancho": (300, 3000), "alto": (300, 3500)},
    ProductType.MOSQUITERA: {"ancho": (200, 3000), "alto": (200, 3000)},
}

DEFAULT_REQUIRED_FIELDS: dict[ProductType, tuple[CampoRequerible, ...]] = {
    ProductType.TOLDO: (
        "ancho",
        "salida",
        "color_tejido",
        "color_estructura",
        "accionamiento",
        "lado_mando",
    ),
    ProductType.PERSIANA: ("ancho", "alto", "color_tejido", "accionamiento", "lado_mando"),
    ProductType.ESTOR: ("ancho", "alto", "color_tejido", "lado_mando"),
    ProductType.MOSQUITERA: ("ancho", "alto", "color_estructura", "subtipo"),
    ProductType.OTRO: (),
}


class CompanyProfile(BaseModel):
    """Configuration for one workshop: required fields, ranges, conventions."""

    model_config = {"extra": "forbid"}

    nombre: str
    idioma_ui: str = "es"
    unidad_salida: Literal["mm", "cm"] = "mm"
    requeridos: dict[ProductType, list[CampoRequerible]] = Field(
        default_factory=lambda: {k: list(v) for k, v in DEFAULT_REQUIRED_FIELDS.items()}
    )
    opcionales_ignorar: list[str] = Field(default_factory=list)
    medidas_por_defecto: Literal["hueco", "tela", "total"] = "hueco"
    convencion_lado: Literal["desde_dentro", "desde_fuera"] = "desde_dentro"
    rangos: dict[ProductType, dict[str, tuple[int, int]]] = Field(
        default_factory=lambda: {k: dict(v) for k, v in DEFAULT_RANGES_MM.items()}
    )
    columnas_excel: list[str] = Field(default_factory=lambda: list(DEFAULT_EXCEL_COLUMNS))

    @field_validator("rangos")
    @classmethod
    def _rangos_validos(
        cls, value: dict[ProductType, dict[str, tuple[int, int]]]
    ) -> dict[ProductType, dict[str, tuple[int, int]]]:
        for producto, campos in value.items():
            for campo, (minimo, maximo) in campos.items():
                if minimo >= maximo:
                    raise ValueError(
                        f"Rango inválido para {producto}.{campo}: [{minimo}, {maximo}]"
                    )
        return value

    def campos_requeridos(self, tipo: ProductType) -> list[CampoRequerible]:
        """Required fields for a product type, defaulting to the built-in list."""
        return self.requeridos.get(tipo, list(DEFAULT_REQUIRED_FIELDS.get(tipo, ())))

    def rango_mm(self, tipo: ProductType, campo: str) -> tuple[int, int] | None:
        """Sensible-value range (mm) for a field of a product type, if any."""
        por_tipo = self.rangos.get(tipo)
        if por_tipo is None:
            por_tipo = DEFAULT_RANGES_MM.get(tipo, {})
        return por_tipo.get(campo)


def load_profile(path: str | Path) -> CompanyProfile:
    """Load and validate a CompanyProfile from a YAML file."""
    path = Path(path)
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return CompanyProfile.model_validate(data)


def save_profile(profile: CompanyProfile, path: str | Path) -> None:
    """Serialize a CompanyProfile to YAML."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = profile.model_dump(mode="json")
    with path.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(data, fh, allow_unicode=True, sort_keys=False)


def list_profiles(profiles_dir: str | Path = "profiles") -> list[Path]:
    """List all profile YAML files in a directory, sorted by name."""
    directory = Path(profiles_dir)
    if not directory.exists():
        return []
    return sorted(directory.glob("*.yaml"))
