"""Canonical, versioned data contracts for the TRUTH ENGINE v5.0 MVP.

These records describe evidence and workflow state. They do not certify that a
real-world claim is true merely because the record validates.
"""
from __future__ import annotations

from datetime import datetime, timezone
import math
from enum import StrEnum
import re
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SCHEMA_VERSION = "1.0.0"
ZERO_HASH = "0" * 64


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class StrictRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True, str_strip_whitespace=True)

    schema_version: Literal["1.0.0"] = SCHEMA_VERSION

    @field_validator("*", mode="before", check_fields=False)
    @classmethod
    def reject_non_json_or_non_finite_container_values(cls, value: Any) -> Any:
        def inspect(item: Any, location: str) -> None:
            if isinstance(item, float) and not math.isfinite(item):
                raise ValueError(f"non-finite number is not permitted at {location}")
            if isinstance(item, dict):
                for key, child in item.items():
                    if not isinstance(key, str):
                        raise ValueError(f"JSON object keys must be strings at {location}")
                    inspect(child, f"{location}.{key}")
            elif isinstance(item, (list, tuple)):
                for index, child in enumerate(item):
                    inspect(child, f"{location}[{index}]")
        if isinstance(value, (dict, list, tuple)):
            inspect(value, cls.__name__)
        return value

    @field_validator("created_at", "updated_at", "reviewed_at", "occurred_at", "performed_at", "published_at", "event_or_effective_at", "accessed_at", mode="before", check_fields=False)
    @classmethod
    def normalize_utc_timestamps(cls, value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, str):
            if value.endswith("Z"):
                value = value[:-1] + "+00:00"
            try:
                value = datetime.fromisoformat(value)
            except ValueError as exc:
                raise ValueError("timestamp must be valid ISO 8601") from exc
        if not isinstance(value, datetime):
            return value
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")
        return value.astimezone(timezone.utc)