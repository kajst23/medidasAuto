"""Gemini provider adapter (google-genai SDK).

Uses structured output (a JSON schema derived straight from our Pydantic
``ExtractionResult`` model) with ``temperature=0`` and no streaming, per the
product spec. TLS verification is never disabled; the SDK's own HTTPS
client handles certificate trust (backed by ``certifi``), which is also
where a Windows certificate-store issue should be fixed if it ever comes up
— never by turning verification off.

Gemini's structured-output schema is a restricted OpenAPI subset that has
no ``additionalProperties`` field. Our domain models set
``extra="forbid"``, which makes Pydantic emit ``"additionalProperties":
false`` on every object schema — the SDK passes that straight through, and
the API rejects the whole request with ``400 INVALID_ARGUMENT: Unknown
name additional_properties at generation_config.response_schema``. So we
build the schema ourselves and strip that key recursively before handing
it to the SDK (see ``_strip_additional_properties`` below), instead of
letting the SDK derive the schema from the class internally.

NOTE (honesty, per project rules): this adapter has not been exercised
against the real Gemini API in this environment — there is no
``GEMINI_API_KEY`` configured here. It is implemented against the
documented google-genai SDK surface and exercised only through
``MockProvider`` in the test suite. Run ``scripts/eval_extraction.py`` with
a real key to validate it end-to-end.
"""

from __future__ import annotations

from typing import Any

from medidasauto.domain.models import ExtractionResult
from medidasauto.extraction.providers.base import (
    ExtractionUsage,
    LLMProvider,
    RetryableProviderError,
)

_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


def _strip_additional_properties(node: Any) -> Any:
    """Recursively remove every ``additionalProperties`` key from a JSON schema.

    Gemini's ``response_schema`` doesn't support this OpenAPI keyword at
    all (not even ``false``), while Pydantic v2 adds it automatically for
    any model with ``extra="forbid"`` — which all of our domain models
    use. Walks dicts and lists (schemas nest through both, e.g. ``$defs``,
    ``properties``, ``items``) so no occurrence survives, wherever it is.
    """
    if isinstance(node, dict):
        return {
            key: _strip_additional_properties(value)
            for key, value in node.items()
            if key != "additionalProperties"
        }
    if isinstance(node, list):
        return [_strip_additional_properties(item) for item in node]
    return node


class GeminiProvider(LLMProvider):
    """Adapter for Google's Gemini models via the ``google-genai`` SDK."""

    name = "gemini"

    def __init__(self, api_key: str, model: str, max_retries: int = 4) -> None:
        super().__init__(max_retries=max_retries)
        if not api_key:
            raise ValueError("GEMINI_API_KEY no está configurada.")
        if not model:
            raise ValueError(
                "LLM_MODEL no está configurado. Consulte la documentación de Gemini "
                "para elegir un nombre de modelo actual; no lo adivine."
            )
        # Imported lazily so the package doesn't hard-require the SDK for
        # users who only use the Anthropic or Mock provider.
        from google import genai

        self._client = genai.Client(api_key=api_key)
        self._model = model
        self._response_schema = _strip_additional_properties(ExtractionResult.model_json_schema())

    def _call_raw(self, system_prompt: str, user_prompt: str) -> tuple[str, ExtractionUsage]:
        from google.genai import errors as genai_errors
        from google.genai import types

        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0,
                    response_mime_type="application/json",
                    response_schema=self._response_schema,
                ),
            )
        except genai_errors.APIError as exc:
            status = getattr(exc, "code", None) or getattr(exc, "status_code", None)
            if status in _RETRYABLE_STATUS_CODES:
                raise RetryableProviderError(str(exc)) from exc
            raise
        except TimeoutError as exc:
            raise RetryableProviderError(str(exc)) from exc

        if not response.text:
            raise RetryableProviderError("Respuesta vacía del modelo Gemini.")
        usage = self._extract_usage(response)
        return response.text, usage

    @staticmethod
    def _extract_usage(response: Any) -> ExtractionUsage:
        meta = getattr(response, "usage_metadata", None)
        if meta is None:
            return ExtractionUsage()
        return ExtractionUsage(
            input_tokens=getattr(meta, "prompt_token_count", 0) or 0,
            output_tokens=getattr(meta, "candidates_token_count", 0) or 0,
        )
