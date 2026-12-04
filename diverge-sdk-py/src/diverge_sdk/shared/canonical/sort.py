"""Every object key sorted, at every depth."""

from __future__ import annotations

from typing import Any

__all__ = ["sort_object_keys"]


def sort_object_keys(value: Any) -> Any:
    """`value` with every object key sorted at every depth (inside
    nested objects and inside arrays alike), as a new value; the one
    given is not touched.

    Python's own string order is by code point, which is the order of
    the UTF-8 bytes the Rust sorts by. Array ELEMENT order is
    deliberately untouched: an array is ordered data, and reordering
    it would change what the value says, not just how it was
    spelled."""
    if isinstance(value, dict):
        return {key: sort_object_keys(value[key]) for key in sorted(value)}  # type: ignore[arg-type]
    if isinstance(value, list):
        return [sort_object_keys(item) for item in value]  # type: ignore[misc]
    return value
