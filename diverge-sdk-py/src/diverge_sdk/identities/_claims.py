"""What a JWT says, read without its signature checked."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any

from . import _base64url

__all__: list[str] = []

THUMBPRINT_LEN = 32
"""The bytes of an RFC 7638 SHA-256 thumbprint."""

I64_MAX = (1 << 63) - 1
I64_MIN = -(1 << 63)


@dataclass(frozen=True)
class Confirmation:
    """RFC 7800's `cnf`, as far as it is read: `jkt`, the RFC 7638
    SHA-256 thumbprint of the key a token is bound to, RFC 9449 §6.1,
    as unpadded base64url."""

    jkt: str | None

    def thumbprint(self) -> bytes | None:
        """The thumbprint the claim names: its `jkt`, where that is
        thirty-two bytes as base64url. `None` for any other."""
        if self.jkt is None:
            return None
        data = _base64url.decode(self.jkt, True)
        return data if data is not None and len(data) == THUMBPRINT_LEN else None


@dataclass(frozen=True)
class Claims:
    """The claims read: the issuer, the subject, the expiry in seconds
    since the Unix epoch, and the key the token names."""

    iss: str | None
    sub: str | None
    exp: int | None
    cnf: Confirmation | None


def is_i64(value: Any) -> bool:
    """Whether `value` is a JSON integer an `i64` holds."""
    return isinstance(value, int) and not isinstance(value, bool) and I64_MIN <= value <= I64_MAX


def segment(jwt: str, at: int) -> Any:
    """The JSON of `jwt`'s segment `at`, base64url-decoded, or `None`
    where it is none."""
    parts = jwt.split(".")
    if at >= len(parts):
        return None
    data = _base64url.decode(parts[at], True)
    if data is None:
        return None
    try:
        return json.loads(data.decode("utf-8"))
    except ValueError:
        return None


def claims(jwt: str) -> Claims | None:
    """The claims of `jwt`, its payload read and nothing checked; `None`
    when it is no JWT, or a claim read is not of its type. A token
    taken from the issuer's token endpoint itself is read so, where
    nothing stands between the two but TLS; any other token only for
    its `iss`, to choose the keys its signature is then checked
    against."""
    payload = segment(jwt, 1)
    if not isinstance(payload, dict):
        return None
    read: dict[str, Any] = payload  # pyright: ignore[reportUnknownVariableType]
    iss = read.get("iss")
    sub = read.get("sub")
    exp = read.get("exp")
    cnf = read.get("cnf")
    if (iss is not None and not isinstance(iss, str)) or (sub is not None and not isinstance(sub, str)):
        return None
    if exp is not None and not is_i64(exp):
        return None
    confirmation: Confirmation | None = None
    if cnf is not None:
        if not isinstance(cnf, dict):
            return None
        jkt = cnf.get("jkt")  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        if jkt is not None and not isinstance(jkt, str):
            return None
        confirmation = Confirmation(jkt)
    return Claims(iss, sub, exp, confirmation)


def now() -> int:
    """Now, in whole seconds since the Unix epoch."""
    return int(time.time())


def saturating(value: int) -> int:
    """`value` held to an `i64`, as the Rust's saturating sums are."""
    return max(I64_MIN, min(I64_MAX, value))
