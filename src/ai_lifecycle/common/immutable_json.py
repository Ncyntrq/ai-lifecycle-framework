"""Detached finite JSON objects for new immutable public contracts."""

import math
from collections.abc import Mapping
from types import MappingProxyType
from typing import Annotated, Any

from pydantic import JsonValue, PlainSerializer, PlainValidator, TypeAdapter

_JSON_OBJECT = TypeAdapter(dict[str, JsonValue])


def json_object_value(value: Any) -> Any:
    """Produce ordinary JSON containers without sharing mutable nested values."""
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("JSON object keys must be strings")
        return {key: json_object_value(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [json_object_value(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("JSON numbers must be finite")
    return value


def _freeze(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(item) for item in value)
    return value


def _immutable_object(value: Any) -> Mapping[str, Any]:
    validated = _JSON_OBJECT.validate_python(json_object_value(value), strict=True)
    return MappingProxyType({key: _freeze(item) for key, item in validated.items()})


def same_json_value(left: Any, right: Any) -> bool:
    """Compare validated JSON structurally without Python's bool/number coercion."""
    if isinstance(left, Mapping) and isinstance(right, Mapping):
        return left.keys() == right.keys() and all(
            isinstance(key, str) and same_json_value(left[key], right[key]) for key in left
        )
    if isinstance(left, (list, tuple)) and isinstance(right, (list, tuple)):
        return len(left) == len(right) and all(
            same_json_value(a, b) for a, b in zip(left, right, strict=True)
        )
    return (
        type(left) is type(right)
        and type(left) in (type(None), bool, int, float, str)
        and (not isinstance(left, float) or math.isfinite(left))
        and bool(left == right)
    )


ImmutableJSONObject = Annotated[
    Mapping[str, Any],
    PlainValidator(_immutable_object),
    PlainSerializer(json_object_value, return_type=dict[str, Any]),
]
