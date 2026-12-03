"""A token, handed out."""

from __future__ import annotations

from typing import NoReturn

__all__ = ["Token"]


class Token:
    """An access token or an ID token, good until `expires`.

    It has no way out but `expose`: it prints, reprs and formats as
    `Token(<hidden>)`, and refuses to be pickled or copied out by
    `vars`.
    """

    __slots__ = ("_value", "_expires")

    def __init__(self, value: str, expires: int) -> None:
        """The token `value`, good until `expires`."""
        self._value = value
        self._expires = expires

    def expose(self) -> str:
        """The token itself, for the wire."""
        return self._value

    @property
    def expires(self) -> int:
        """When it stops being good, in seconds since the Unix epoch."""
        return self._expires

    def __repr__(self) -> str:
        return "Token(<hidden>)"

    __str__ = __repr__

    def __format__(self, spec: str) -> str:
        return "Token(<hidden>)"

    def __reduce__(self) -> NoReturn:
        raise TypeError("a token is not pickled")
