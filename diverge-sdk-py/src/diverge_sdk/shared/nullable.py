"""A member an edit may leave, clear or replace.

An edit names each member three ways: absent leaves the record's,
`null` clears it, and a value replaces it. The Rust reads that as
`Option<Option<T>>` and needs a deserializer to keep a present `null`
apart from absence; here the member is `Nullable[T]`, whose default is
pydantic's `MISSING`: absent stays `MISSING` (and is not written),
`null` is `None`, a value is the value.
"""

from __future__ import annotations

from typing import Any, TypeVar

from pydantic import MISSING
from typing_extensions import TypeAliasType

__all__ = ["Nullable", "MISSING", "deserialize"]

T = TypeVar("T")

Nullable = TypeAliasType("Nullable", "T | None | MISSING", type_params=(T,))  # type: ignore[valid-type]
"""A member an edit may leave (`MISSING`, the default, not written),
clear (`None`, written `null`) or replace (a value)."""


def deserialize(value: Any) -> Any:
    """A present member, as it is: `null` as `None`, a value as the
    value. Absence never reaches here: the member's default makes it
    `MISSING`. Kept for the Rust's name; a `Nullable` member does this
    by itself."""
    return value
