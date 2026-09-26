"""Shared pytest fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

from medidasauto.domain.profiles import CompanyProfile, load_profile

PROFILES_DIR = Path(__file__).resolve().parent.parent / "profiles"


@pytest.fixture
def generic_profile() -> CompanyProfile:
    return load_profile(PROFILES_DIR / "generic.yaml")


@pytest.fixture
def toldos_profile() -> CompanyProfile:
    return load_profile(PROFILES_DIR / "toldos.yaml")


@pytest.fixture
def persianas_mosquiteras_profile() -> CompanyProfile:
    return load_profile(PROFILES_DIR / "persianas_mosquiteras.yaml")


@pytest.fixture
def minimal_profile() -> CompanyProfile:
    """A profile that requires almost nothing, to test that silence holds."""
    return CompanyProfile(
        nombre="Perfil mínimo",
        requeridos={
            "TOLDO": [],
            "PERSIANA": [],
            "ESTOR": [],
            "MOSQUITERA": [],
            "OTRO": [],
        },
    )
