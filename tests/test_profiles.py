"""Tests for company profile loading and validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from medidasauto.domain.models import ProductType
from medidasauto.domain.profiles import CompanyProfile, load_profile


def test_load_generic_profile(generic_profile: CompanyProfile) -> None:
    assert generic_profile.nombre
    assert generic_profile.campos_requeridos(ProductType.TOLDO) == [
        "ancho",
        "salida",
        "color_tejido",
        "color_estructura",
        "accionamiento",
        "lado_mando",
    ]


def test_load_toldos_profile(toldos_profile: CompanyProfile) -> None:
    assert toldos_profile.campos_requeridos(ProductType.PERSIANA) == ["ancho", "alto"]


def test_load_persianas_mosquiteras_profile(
    persianas_mosquiteras_profile: CompanyProfile,
) -> None:
    assert persianas_mosquiteras_profile.campos_requeridos(ProductType.TOLDO) == ["ancho"]


def test_rango_mm_lookup(generic_profile: CompanyProfile) -> None:
    assert generic_profile.rango_mm(ProductType.TOLDO, "ancho") == (1000, 12000)
    assert generic_profile.rango_mm(ProductType.OTRO, "ancho") is None


def test_all_three_builtin_profiles_load(
    generic_profile: CompanyProfile,
    toldos_profile: CompanyProfile,
    persianas_mosquiteras_profile: CompanyProfile,
) -> None:
    assert {generic_profile.nombre, toldos_profile.nombre, persianas_mosquiteras_profile.nombre}


def test_invalid_range_rejected() -> None:
    with pytest.raises(ValidationError):
        CompanyProfile(nombre="Malo", rangos={"TOLDO": {"ancho": (500, 100)}})


def test_minimal_profile_requires_nothing(minimal_profile: CompanyProfile) -> None:
    assert minimal_profile.campos_requeridos(ProductType.TOLDO) == []


def test_load_profile_from_path(tmp_path) -> None:
    path = tmp_path / "custom.yaml"
    path.write_text(
        "nombre: Custom\nrequeridos:\n  TOLDO: [ancho]\n",
        encoding="utf-8",
    )
    profile = load_profile(path)
    assert profile.nombre == "Custom"
    assert profile.campos_requeridos(ProductType.TOLDO) == ["ancho"]
