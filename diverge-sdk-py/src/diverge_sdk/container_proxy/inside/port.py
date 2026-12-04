"""The port the program listens on, and the proxy dials."""

from __future__ import annotations

import os
import re

__all__ = ["DEFAULT_PORT", "PORT_VARIABLE", "port", "port_of"]

DEFAULT_PORT = 8080
"""The port the program listens on when the environment does not say
otherwise."""

PORT_VARIABLE = "PORT"
"""The environment variable that names another port."""

_NUMBER = re.compile(r"\+?[0-9]+")


def port_of(value: str | None) -> int:
    """The port `value` names, by the rules of `port`: a decimal number in
    `1..=65535`, a leading `+` allowed as an unsigned integer's parse
    allows one, no surrounding whitespace; anything else
    `DEFAULT_PORT`."""
    if value is None or _NUMBER.fullmatch(value) is None:
        return DEFAULT_PORT
    number = int(value)
    return number if 1 <= number <= 65535 else DEFAULT_PORT


def port() -> int:
    """The port the program listens on, and the proxy dials.

    `DEFAULT_PORT`, `8080`, unless the environment names another in
    `PORT_VARIABLE` (`PORT`, the name every platform already uses) and
    names a valid one. The program binds it; the proxy dials it; both read
    the same environment, so the number is never written in two places.
    The rules, in order:

    1. `PORT_VARIABLE` set, and its value a decimal number in `1..=65535`:
       that number. Surrounding whitespace is not part of a number, and is
       not tolerated.
    2. Otherwise (unset, empty, not a number, `0`, or out of range)
       `DEFAULT_PORT`.

    Read every time it is called: the environment is the source, and
    nothing here caches it."""
    return port_of(os.environ.get(PORT_VARIABLE))
