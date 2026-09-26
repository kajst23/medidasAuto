"""Anthropic provider adapter (Claude models via the ``anthropic`` SDK).

The Messages API has no native "JSON schema" response mode, so structured
output is obtained by forcing a single tool call whose input schema is our
``ExtractionResult`` Pydantic schema — a well-established pattern for this
API. ``temperature=0``, no streaming, TLS verification always on (the SDK's
default httpx client, backed by ``certifi``).

NOTE (honesty, per project rules): this adapter has not been exercised
against the real Anthropic API in this environment — there is no
``ANTHROPIC_API_KEY`` configured here. It is implemented against the
documented SDK surface and exercised only through ``MockProvider`` in the
test suite. Run ``scripts/eval_extraction.py`` with a real key to validate
it end-to-end.
"""

from __future__ import annotations

import json

from medidasauto.domain.models import ExtractionResult
from medidasauto.extraction.providers.base import (
    ExtractionUsage,
    LLMProvider,
    RetryableProviderError,
)

_TOOL_NAME = "extraer_pedidos"
_MAX_OUTPUT_TOKENS = 8192
_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class AnthropicProvider(LLMProvider):
    """Adapter for Claude models via the ``anthropic`` SDK."""

    name = "anthropic"

    def __init__(self, api_key: str, model: str, max_retries: int = 4) -> None:
        super().__init__(max_retries=max_retries)
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY no está configurada.")
        if not model:
            raise ValueError(
                "LLM_MODEL no está configurado. Consulte la documentación de Anthropic "
                "para elegir un nombre de modelo actual; no lo adivine."
            )
        import anthropic

        self._anthropic = anthropic
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model
        self._tool_schema = ExtractionResult.model_json_schema()

    def _call_raw(self, system_prompt: str, user_prompt: str) -> tuple[str, ExtractionUsage]:
        a = self._anthropic
        try:
            # `temperature` is a documented Messages API parameter; the installed
            # SDK's typed overloads for `.create()` don't all list it, hence the
            # ignore below — this is a stub-completeness issue, not a real error.
            message = self._client.messages.create(  # type: ignore[call-overload]
                model=self._model,
                max_tokens=_MAX_OUTPUT_TOKENS,
                temperature=0,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
                tools=[
                    {
                        "name": _TOOL_NAME,
                        "description": "Registra los pedidos extraídos de los mensajes del cliente.",
                        "input_schema": self._tool_schema,
                    }
                ],
                tool_choice={"type": "tool", "name": _TOOL_NAME},
            )
        except (
            a.RateLimitError,
            a.APITimeoutError,
            a.APIConnectionError,
            a.InternalServerError,
            a.OverloadedError,
        ) as exc:
            raise RetryableProviderError(str(exc)) from exc
        except a.APIStatusError as exc:
            if exc.status_code in _RETRYABLE_STATUS_CODES:
                raise RetryableProviderError(str(exc)) from exc
            raise

        tool_use = next(
            (block for block in message.content if getattr(block, "type", None) == "tool_use"),
            None,
        )
        if tool_use is None:
            raise RetryableProviderError("La respuesta no contiene el bloque tool_use esperado.")

        raw_json = json.dumps(tool_use.input)
        usage = ExtractionUsage(
            input_tokens=getattr(message.usage, "input_tokens", 0) or 0,
            output_tokens=getattr(message.usage, "output_tokens", 0) or 0,
        )
        return raw_json, usage
