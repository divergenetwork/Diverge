"""Not at all, or as `T` says."""

from __future__ import annotations

from typing import Annotated, Any, Literal, TypeVar

from pydantic import BeforeValidator, Field
from typing_extensions import TypeAliasType

__all__ = ["FalseOr", "FALSE", "is_false", "as_ref"]

T = TypeVar("T")


def _false(value: Any) -> Any:
    if value is not False:
        raise ValueError("`false` or an object")
    return value


FALSE = Annotated[Literal[False], BeforeValidator(_false)]
"""The boolean `false` and nothing else: not `0`, not `true`."""

FalseOr = TypeAliasType(
    "FalseOr",
    Annotated[FALSE | T, Field(union_mode="left_to_right")],
    type_params=(T,),
)
"""Something an image's program does not do, or does as `T` says.

On the wire, the boolean `false` or `T` as it is, an object:
`"chat": false`, `"chat": {...}`. The rules:

1. `false` is `False`.
2. An object is read as `T`, by `T`'s own rules.
3. `true` does not validate: there is no doing it without saying how.
4. Any other value (`null`, a number, a string, an array) does not
   validate.
5. The default, what a member left absent means, is `False`."""


def is_false(value: object) -> bool:
    """Whether this is `false`: what a member left absent means. For
    `Field(exclude_if=...)`, as serde's `skip_serializing_if`."""
    return value is False


def as_ref(value: Literal[False] | T) -> T | None:
    """What `T` says, where there is one."""
    return None if value is False else value
