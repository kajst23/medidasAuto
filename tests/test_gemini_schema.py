"""Regression test for the Gemini `additionalProperties` schema bug.

Gemini's structured-output schema rejects any `additionalProperties` key
with `400 INVALID_ARGUMENT: Unknown name additional_properties at
generation_config.response_schema`. Pydantic v2 adds that key automatically
for every model using `extra="forbid"` (all of our domain models do), so
GeminiProvider must strip it recursively before the schema ever reaches
the API. No network call is made here — only schema construction.
"""

from __future__ import annotations

from typing import Any

from medidasauto.domain.models import ExtractionResult
from medidasauto.extraction.providers.gemini import GeminiProvider, _strip_additional_properties


def _contains_key(node: Any, key: str) -> bool:
    if isinstance(node, dict):
        if key in node:
            return True
        return any(_contains_key(value, key) for value in node.values())
    if isinstance(node, list):
        return any(_contains_key(item, key) for item in node)
    return False


def test_raw_pydantic_schema_has_additional_properties() -> None:
    """Sanity check: confirms the bug's root cause still applies to our models."""
    raw_schema = ExtractionResult.model_json_schema()
    assert _contains_key(raw_schema, "additionalProperties")


def test_strip_additional_properties_removes_all_occurrences() -> None:
    raw_schema = ExtractionResult.model_json_schema()
    cleaned = _strip_additional_properties(raw_schema)
    assert not _contains_key(cleaned, "additionalProperties")


def test_strip_additional_properties_preserves_other_keys() -> None:
    raw_schema = ExtractionResult.model_json_schema()
    cleaned = _strip_additional_properties(raw_schema)
    assert cleaned["type"] == "object"
    assert "properties" in cleaned
    assert "lineas" in cleaned["properties"]


def test_strip_additional_properties_handles_nested_defs_and_lists() -> None:
    schema = {
        "type": "object",
        "additionalProperties": False,
        "$defs": {
            "Nested": {
                "type": "object",
                "additionalProperties": False,
                "properties": {"x": {"type": "string"}},
            }
        },
        "properties": {
            "items": {
                "type": "array",
                "items": {"$ref": "#/$defs/Nested", "additionalProperties": False},
            }
        },
    }
    cleaned = _strip_additional_properties(schema)
    assert not _contains_key(cleaned, "additionalProperties")
    assert cleaned["$defs"]["Nested"]["properties"]["x"]["type"] == "string"


def test_strip_additional_properties_leaves_non_dict_values_untouched() -> None:
    assert _strip_additional_properties("hello") == "hello"
    assert _strip_additional_properties(42) == 42
    assert _strip_additional_properties(None) is None


def test_gemini_provider_builds_a_clean_response_schema() -> None:
    """End-to-end (schema-construction-only, no network call) regression check."""
    provider = GeminiProvider(api_key="dummy-test-key", model="dummy-test-model")
    assert not _contains_key(provider._response_schema, "additionalProperties")
    assert provider._response_schema["type"] == "object"
