"""Bytes as the UTF-8 text they must be, or the error saying which."""

from __future__ import annotations

__all__ = ["text"]


def text(data: bytes, error: Exception) -> str:
    """`data` as UTF-8; `error` raised when it is not."""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as cause:
        raise error from cause
