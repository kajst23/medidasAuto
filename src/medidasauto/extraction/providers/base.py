"""Common LLM provider interface: retry/backoff and JSON-schema parsing live here.

Each concrete provider only implements ``_call_raw`` — making the actual API
call and returning the raw JSON text plus usage stats. Retrying on
429/5xx/timeout and parsing+validating the response into an
``ExtractionResult`` is shared logic, so every provider behaves the same
way under transient failures.
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass

from pydantic import ValidationError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from medidasauto.domain.models import ExtractionResult


class RetryableProviderError(Exception):
    """Raised by a provider adapter on a transient failure (429/5xx/timeout)."""


class ExtractionParseError(Exception):
    """Raised when the provider's response isn't valid JSON matching our schema."""


@dataclass(frozen=True)
class ExtractionUsage:
    """Token/cost bookkeeping for one API call — never message content."""

    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float | None = None


class LLMProvider(ABC):
    """Base class all provider adapters implement."""

    name: str = "base"

    def __init__(self, max_retries: int = 4) -> None:
        self.max_retries = max_retries

    @abstractmethod
    def _call_raw(self, system_prompt: str, user_prompt: str) -> tuple[str, ExtractionUsage]:
        """Make the actual API call. Return raw JSON text and usage stats.

        Must raise ``RetryableProviderError`` on 429/5xx/timeout so the
        shared retry wrapper in ``extract`` can back off and retry.
        """
        raise NotImplementedError

    def extract(
        self, system_prompt: str, user_prompt: str
    ) -> tuple[ExtractionResult, ExtractionUsage]:
        """Call the LLM with retry/backoff, then parse+validate the JSON response."""
        call_with_retry = retry(
            reraise=True,
            stop=stop_after_attempt(self.max_retries + 1),
            wait=wait_exponential(multiplier=1, min=1, max=20),
            retry=retry_if_exception_type(RetryableProviderError),
        )(self._call_raw)

        raw_json, usage = call_with_retry(system_prompt, user_prompt)
        try:
            data = json.loads(raw_json)
            result = ExtractionResult.model_validate(data)
        except (json.JSONDecodeError, ValidationError) as exc:
            raise ExtractionParseError(str(exc)) from exc
        return result, usage
