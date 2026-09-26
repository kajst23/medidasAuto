"""Tests for the extraction orchestration (extractor.py) using MockProvider."""

from __future__ import annotations

from medidasauto.domain.models import ProductType
from medidasauto.domain.profiles import CompanyProfile
from medidasauto.extraction.extractor import extract_messages
from medidasauto.extraction.providers.mock import MockProvider
from medidasauto.extraction.splitter import build_messages


def test_extracts_simple_toldo(generic_profile: CompanyProfile) -> None:
    from medidasauto.config import Settings

    mensajes = build_messages(
        ["Hola, quiero 2 toldos de 4x3 gris antracita con motor y mando a la derecha."]
    )
    result = extract_messages(mensajes, MockProvider(), generic_profile, Settings())
    assert len(result.lineas) == 1
    linea = result.lineas[0]
    assert linea.tipo_producto == ProductType.TOLDO
    assert linea.cantidad == 2
    assert linea.ancho_valor == 4.0
    assert linea.salida_valor == 3.0
    assert linea.accionamiento == "motor"
    assert linea.lado_mando == "derecha"


def test_extracts_estor_with_explicit_dims(generic_profile: CompanyProfile) -> None:
    from medidasauto.config import Settings

    mensajes = build_messages(["Quiero un estor de 120 cm de ancho y 150 cm de alto beige."])
    result = extract_messages(mensajes, MockProvider(), generic_profile, Settings())
    assert len(result.lineas) == 1
    linea = result.lineas[0]
    assert linea.tipo_producto == ProductType.ESTOR
    assert linea.ancho_valor == 120.0
    assert linea.ancho_unidad == "cm"
    assert linea.alto_valor == 150.0


def test_price_question_has_no_order(generic_profile: CompanyProfile) -> None:
    from medidasauto.config import Settings

    mensajes = build_messages(["¿Cuánto cuesta más o menos un toldo para un balcón?"])
    result = extract_messages(mensajes, MockProvider(), generic_profile, Settings())
    assert len(result.lineas) == 0
    assert len(result.mensajes_sin_pedido) == 1


def test_batching_processes_all_messages(generic_profile: CompanyProfile) -> None:
    from medidasauto.config import Settings

    textos = [f"Quiero una persiana blanca {100 + i}x120." for i in range(5)]
    mensajes = build_messages(textos)
    settings = Settings(batch_max_messages=2)
    result = extract_messages(mensajes, MockProvider(), generic_profile, settings)
    ids_procesados = {linea.id_mensaje for linea in result.lineas}
    assert ids_procesados == {m.id for m in mensajes}
    assert result.num_llamadas_api == 3  # 5 messages, batches of 2 -> 3 calls


def test_empty_input_returns_empty_result(generic_profile: CompanyProfile) -> None:
    from medidasauto.config import Settings

    result = extract_messages([], MockProvider(), generic_profile, Settings())
    assert result.lineas == []
    assert result.mensajes_con_error == []


def test_no_recognizable_product_flagged() -> None:
    from pathlib import Path

    from medidasauto.config import Settings
    from medidasauto.domain.profiles import load_profile

    profile = load_profile(Path(__file__).parent.parent / "profiles" / "generic.yaml")
    mensajes = build_messages(["Saludos cordiales, un placer conocerles."])
    result = extract_messages(mensajes, MockProvider(), profile, Settings())
    assert len(result.lineas) == 0
    assert len(result.mensajes_sin_pedido) == 1
