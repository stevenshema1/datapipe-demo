"""JSON-schema definitions and config validation logic for the pipeline.

Provides the default ``CONFIG_SCHEMA`` dictionary (JSON Schema draft-07),
a :class:`ConfigValidationError` exception, and functions to validate
and coerce raw configuration dictionaries.
"""

from __future__ import annotations

import json
from typing import Any


CONFIG_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "properties": {
        "input": {"type": "string", "minLength": 1},
        "delimiter": {"type": "string", "default": ","},
        "encoding": {"type": "string", "default": "utf-8"},
        "has_header": {"type": "boolean", "default": True},
        "skip_rows": {"type": "integer", "minimum": 0, "default": 0},
        "drop_nulls": {"oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}]},
        "fill_nulls": {"type": ["string", "number", "null"]},
        "fill_strategy": {"type": "string", "enum": ["mean", "median", "mode", "ffill", "bfill"]},
        "dedup": {"oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}]},
        "group_by": {"oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}]},
        "agg": {"type": "object", "additionalProperties": {"type": "string"}},
        "output": {"type": "string"},
        "format": {"type": "string", "enum": ["csv", "html", "console", "pdf"]},
        "report_title": {"type": "string", "default": "Data Report"},
        "profile": {"type": "boolean", "default": False},
        "summary": {"type": "boolean", "default": False},
    },
    "required": ["input"],
    "additionalProperties": True,
}


class ConfigValidationError(Exception):
    """Raised when a pipeline configuration is invalid."""

    pass


def validate_config(config: dict[str, Any], schema: dict[str, Any] | None = None) -> list[str]:
    """Validate a config dictionary against a JSON schema.

    Checks required fields, type correctness, enum membership, and
    numeric minimums.

    Args:
        config: The configuration dictionary to validate.
        schema: A JSON schema dict (defaults to ``CONFIG_SCHEMA``).

    Returns:
        A list of error messages (empty if the config is valid).
    """
    errors: list[str] = []
    schema = schema or CONFIG_SCHEMA
    props = schema.get("properties", {})
    required = schema.get("required", [])

    for req in required:
        if req not in config:
            errors.append(f"Missing required field: '{req}'")

    for key, value in config.items():
        if key not in props:
            continue
        prop = props[key]
        expected_type = prop.get("type")
        if expected_type == "string" and not isinstance(value, str):
            errors.append(f"'{key}' must be a string, got {type(value).__name__}")
        elif expected_type == "integer" and not isinstance(value, int):
            errors.append(f"'{key}' must be an integer, got {type(value).__name__}")
        elif expected_type == "boolean" and not isinstance(value, bool):
            errors.append(f"'{key}' must be a boolean, got {type(value).__name__}")
        if "enum" in prop and value not in prop["enum"]:
            errors.append(f"'{key}' must be one of {prop['enum']}, got '{value}'")
        if "minimum" in prop and isinstance(value, (int, float)) and value < prop["minimum"]:
            errors.append(f"'{key}' must be >= {prop['minimum']}, got {value}")

    return errors


def validate_config_file(path: str) -> list[str]:
    """Load a JSON config file and validate it against the schema.

    Args:
        path: Path to a JSON configuration file.

    Returns:
        A list of validation error messages.
    """
    with open(path, "r", encoding="utf-8") as f:
        config = json.load(f)
    return validate_config(config)


def coerce_config(config: dict[str, Any]) -> dict[str, Any]:
    """Coerce string values in a config dict to their expected types.

    Applies schema defaults for missing keys, converts string integers
    to ``int``, and normalises ``"true"`` / ``"false"`` strings to bools.

    Args:
        config: Raw configuration dictionary (e.g. from CLI args).

    Returns:
        A new dictionary with coerced types and defaults applied.
    """
    coerced = dict(config)
    props = CONFIG_SCHEMA.get("properties", {})
    for key, prop in props.items():
        if key not in coerced:
            if "default" in prop:
                coerced[key] = prop["default"]
            continue
        expected = prop.get("type")
        if expected == "integer" and isinstance(coerced[key], str):
            try:
                coerced[key] = int(coerced[key])
            except (ValueError, TypeError):
                pass
        if isinstance(coerced[key], str) and coerced[key].lower() in ("true", "false"):
            if expected == "boolean":
                coerced[key] = coerced[key].lower() == "true"
    return coerced
