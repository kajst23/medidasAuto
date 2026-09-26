"""Orchestrates extraction: batches messages, calls the provider, falls back.

Batching keeps API calls cheap and fast (many messages per call). If a
batch fails to parse or the API keeps failing, we don't lose the whole
batch — we retry its messages one at a time, and only mark a message as
failed if even its own single-message call doesn't work. Logging here is
privacy-safe: ids, timing, token counts, never message content.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

from medidasauto.config import Settings
from medidasauto.domain.models import MensajeSinPedido, OrderLine
from medidasauto.domain.profiles import CompanyProfile
from medidasauto.extraction.prompts import build_system_prompt, build_user_prompt
from medidasauto.extraction.providers.base import (
    ExtractionParseError,
    ExtractionUsage,
    LLMProvider,
    RetryableProviderError,
)
from medidasauto.extraction.splitter import Mensaje

logger = logging.getLogger(__name__)

# Rough approximation for batch sizing only (~4 chars/token for Spanish
# text). Never used for anything billing-accurate — just to keep batches
# under the configured soft token budget.
_CHARS_PER_TOKEN_ESTIMATE = 4


@dataclass(frozen=True)
class MensajeConError:
    """A message that failed extraction even after the single-message fallback."""

    id_mensaje: str
    motivo: str


@dataclass
class ExtractionRunResult:
    """Aggregated result of extracting a whole set of customer messages."""

    lineas: list[OrderLine] = field(default_factory=list)
    mensajes_sin_pedido: list[MensajeSinPedido] = field(default_factory=list)
    mensajes_con_error: list[MensajeConError] = field(default_factory=list)
    usage_total: ExtractionUsage = field(default_factory=ExtractionUsage)
    num_llamadas_api: int = 0


def _estimar_tokens(texto: str) -> int:
    return max(1, len(texto) // _CHARS_PER_TOKEN_ESTIMATE)


def _crear_batches(
    mensajes: list[Mensaje], max_mensajes: int, max_tokens: int
) -> list[list[Mensaje]]:
    """Group messages into batches respecting both size limits."""
    batches: list[list[Mensaje]] = []
    current: list[Mensaje] = []
    current_tokens = 0

    for mensaje in mensajes:
        tokens = _estimar_tokens(mensaje.texto)
        if current and (len(current) >= max_mensajes or current_tokens + tokens > max_tokens):
            batches.append(current)
            current = []
            current_tokens = 0
        current.append(mensaje)
        current_tokens += tokens

    if current:
        batches.append(current)
    return batches


def _sumar_usage(a: ExtractionUsage, b: ExtractionUsage) -> ExtractionUsage:
    costo = None
    if a.estimated_cost_usd is not None or b.estimated_cost_usd is not None:
        costo = (a.estimated_cost_usd or 0.0) + (b.estimated_cost_usd or 0.0)
    return ExtractionUsage(
        input_tokens=a.input_tokens + b.input_tokens,
        output_tokens=a.output_tokens + b.output_tokens,
        estimated_cost_usd=costo,
    )


def _llamar_batch(
    batch: list[Mensaje], provider: LLMProvider, system_prompt: str
) -> tuple[list[OrderLine], list[MensajeSinPedido], ExtractionUsage]:
    user_prompt = build_user_prompt([(m.id, m.texto) for m in batch])
    inicio = time.monotonic()
    resultado, usage = provider.extract(system_prompt, user_prompt)
    duracion = time.monotonic() - inicio
    logger.info(
        "batch procesado: %d mensajes, %.2fs, %d tokens entrada, %d tokens salida",
        len(batch),
        duracion,
        usage.input_tokens,
        usage.output_tokens,
    )
    ids_esperados = {m.id for m in batch}
    ids_recibidos = {linea.id_mensaje for linea in resultado.lineas} | {
        m.id_mensaje for m in resultado.mensajes_sin_pedido
    }
    faltantes = ids_esperados - ids_recibidos
    if faltantes:
        raise ExtractionParseError(f"Faltan {len(faltantes)} mensaje(s) en la respuesta del lote.")
    return resultado.lineas, resultado.mensajes_sin_pedido, usage


def extract_messages(
    mensajes: list[Mensaje],
    provider: LLMProvider,
    profile: CompanyProfile,
    settings: Settings,
) -> ExtractionRunResult:
    """Extract order lines from a list of customer messages.

    Tries batched calls first (fast, cheap); on any failure — a bad/missing
    JSON response, a batch that doesn't cover every message, or a
    provider error that survived its own retries — falls back to calling
    each message in that batch individually, so one bad message never
    takes down the rest of the run.
    """
    if not mensajes:
        return ExtractionRunResult()

    system_prompt = build_system_prompt(profile)
    batches = _crear_batches(mensajes, settings.batch_max_messages, settings.batch_max_tokens)

    result = ExtractionRunResult()

    for batch in batches:
        try:
            lineas, sin_pedido, usage = _llamar_batch(batch, provider, system_prompt)
            result.lineas.extend(lineas)
            result.mensajes_sin_pedido.extend(sin_pedido)
            result.usage_total = _sumar_usage(result.usage_total, usage)
            result.num_llamadas_api += 1
            continue
        except (ExtractionParseError, RetryableProviderError) as exc:
            logger.warning(
                "lote de %d mensaje(s) falló (%s); reintentando uno a uno",
                len(batch),
                type(exc).__name__,
            )
        except Exception:
            logger.exception(
                "lote de %d mensaje(s) falló con un error inesperado; reintentando uno a uno",
                len(batch),
            )

        for mensaje in batch:
            try:
                lineas, sin_pedido, usage = _llamar_batch([mensaje], provider, system_prompt)
                result.lineas.extend(lineas)
                result.mensajes_sin_pedido.extend(sin_pedido)
                result.usage_total = _sumar_usage(result.usage_total, usage)
                result.num_llamadas_api += 1
            except Exception as exc_individual:
                logger.error(
                    "mensaje %s falló definitivamente: %s",
                    mensaje.id,
                    type(exc_individual).__name__,
                )
                result.mensajes_con_error.append(
                    MensajeConError(
                        id_mensaje=mensaje.id,
                        motivo="No se pudo procesar este mensaje tras varios intentos.",
                    )
                )

    return result
