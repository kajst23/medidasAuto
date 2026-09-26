#!/usr/bin/env python3
"""Evaluate real-provider extraction accuracy against tests/fixtures/mensajes_es.yaml.

Runs every fixture message through the configured LLM provider (Gemini or
Anthropic — never Mock, since accuracy on rule-based regex output isn't the
point) and reports per-field accuracy plus missing/extra line counts.
Results are written to reports/eval_<timestamp>.txt (git-ignored).

Usage:
    python scripts/eval_extraction.py

Configuration comes entirely from the environment / .env (LLM_PROVIDER,
LLM_MODEL, GEMINI_API_KEY or ANTHROPIC_API_KEY), same as the app. If no key
is configured for the selected provider, this prints that plainly and exits
without pretending to have run an evaluation.
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from medidasauto.config import Settings, get_settings  # noqa: E402
from medidasauto.domain.profiles import load_profile  # noqa: E402
from medidasauto.extraction.extractor import extract_messages  # noqa: E402
from medidasauto.extraction.providers.base import LLMProvider  # noqa: E402
from medidasauto.extraction.splitter import build_messages  # noqa: E402

FIXTURES_PATH = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "mensajes_es.yaml"
PROFILE_PATH = Path(__file__).resolve().parent.parent / "profiles" / "generic.yaml"
REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"

_CAMPOS_COMPARADOS = (
    "tipo_producto",
    "cantidad",
    "ancho_mm",
    "alto_mm",
    "salida_mm",
    "color_tejido",
    "color_estructura",
    "accionamiento",
    "lado_mando",
)


def _build_provider(settings: Settings) -> LLMProvider | None:
    if not settings.has_api_key_for_current_provider() or settings.llm_provider == "mock":
        return None
    if settings.llm_provider == "gemini":
        from medidasauto.extraction.providers.gemini import GeminiProvider

        return GeminiProvider(
            api_key=settings.gemini_api_key,
            model=settings.llm_model,
            max_retries=settings.llm_max_retries,
        )
    if settings.llm_provider == "anthropic":
        from medidasauto.extraction.providers.anthropic import AnthropicProvider

        return AnthropicProvider(
            api_key=settings.anthropic_api_key,
            model=settings.llm_model,
            max_retries=settings.llm_max_retries,
        )
    return None


def main() -> int:
    settings = get_settings()
    provider = _build_provider(settings)

    if provider is None:
        print(
            "No hay una clave de API configurada para el proveedor seleccionado "
            f"({settings.llm_provider!r}), o el proveedor es 'mock'.\n"
            "La evaluación necesita un proveedor real (Gemini o Anthropic) con su "
            "clave en .env (GEMINI_API_KEY / ANTHROPIC_API_KEY) y LLM_MODEL definido.\n"
            "No se ha ejecutado ninguna evaluación real."
        )
        return 0

    if not settings.llm_model:
        print("LLM_MODEL no está configurado. Defínalo en .env antes de evaluar.")
        return 1

    with FIXTURES_PATH.open("r", encoding="utf-8") as fh:
        fixtures = yaml.safe_load(fh)

    profile = load_profile(PROFILE_PATH)
    textos = [f["texto"].strip() for f in fixtures]
    mensajes = build_messages(textos)
    id_por_fixture = dict(zip((f["id"] for f in fixtures), (m.id for m in mensajes), strict=True))

    print(f"Evaluando {len(fixtures)} mensajes con {settings.llm_provider}/{settings.llm_model}...")
    result = extract_messages(mensajes, provider, profile, settings)

    from medidasauto.extraction.postprocess import process_lines

    rows = process_lines(result.lineas, profile)
    rows_by_msg: dict[str, list] = {}
    for row in rows:
        rows_by_msg.setdefault(row.id_mensaje, []).append(row)

    aciertos: dict[str, int] = dict.fromkeys(_CAMPOS_COMPARADOS, 0)
    totales: dict[str, int] = dict.fromkeys(_CAMPOS_COMPARADOS, 0)
    lineas_faltantes = 0
    lineas_sobrantes = 0
    avisos_falsos_no_exigidos = 0

    for fixture in fixtures:
        msg_id = id_por_fixture[fixture["id"]]
        esperadas = fixture.get("lineas_esperadas", [])
        obtenidas = rows_by_msg.get(msg_id, [])

        if not fixture.get("tiene_pedido", True):
            continue

        lineas_faltantes += max(0, len(esperadas) - len(obtenidas))
        lineas_sobrantes += max(0, len(obtenidas) - len(esperadas))

        for esperada, obtenida in zip(esperadas, obtenidas, strict=False):
            for campo in _CAMPOS_COMPARADOS:
                if campo not in esperada:
                    continue
                totales[campo] += 1
                valor_esperado = esperada[campo]
                valor_obtenido: object = getattr(obtenida, campo, None)
                valor_obtenido_cmp = getattr(valor_obtenido, "value", valor_obtenido)
                if str(valor_obtenido_cmp).lower() == str(valor_esperado).lower():
                    aciertos[campo] += 1

        for obtenida in obtenidas:
            for aviso in obtenida.avisos:
                campos_exigidos = profile.campos_requeridos(obtenida.tipo_producto)
                if (
                    aviso.nivel == "advertencia"
                    and aviso.campo not in campos_exigidos
                    and aviso.campo != "general"
                ):
                    avisos_falsos_no_exigidos += 1

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    report_path = REPORTS_DIR / f"eval_{timestamp}.txt"

    lines_out = [
        f"MedidasAuto — evaluación de extracción ({settings.llm_provider}/{settings.llm_model})",
        f"Fecha (UTC): {timestamp}",
        "",
        "Precisión por campo (solo se cuentan los campos que el fixture especifica):",
    ]
    for campo in _CAMPOS_COMPARADOS:
        total = totales[campo]
        pct = (aciertos[campo] / total * 100) if total else float("nan")
        lines_out.append(
            f"  {campo:<18} {aciertos[campo]:>3}/{total:<3}  ({pct:5.1f}%)"
            if total
            else f"  {campo:<18} sin datos"
        )

    lines_out.extend(
        [
            "",
            f"Líneas esperadas y no devueltas: {lineas_faltantes}",
            f"Líneas devueltas de más: {lineas_sobrantes}",
            f"Avisos sobre campos NO exigidos por el perfil (deberían ser 0): {avisos_falsos_no_exigidos}",
            "",
            f"Mensajes marcados como fallidos tras reintentos: {len(result.mensajes_con_error)}",
            f"Llamadas a la API realizadas: {result.num_llamadas_api}",
            f"Tokens de entrada / salida (total): {result.usage_total.input_tokens} / {result.usage_total.output_tokens}",
        ]
    )

    reporte = "\n".join(lines_out)
    print()
    print(reporte)
    report_path.write_text(reporte, encoding="utf-8")
    print(f"\nInforme guardado en {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
