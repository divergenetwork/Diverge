"""What records a provider."""

from __future__ import annotations

from typing import Literal

__all__ = ["Make"]

Make = Literal["add"]
"""The actions over providers that make a record where there was none.
Snake case on the wire: `"add"`.

- `add`: Record a provider, as `providers.add` does."""
