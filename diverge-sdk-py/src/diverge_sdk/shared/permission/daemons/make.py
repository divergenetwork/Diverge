"""What records a remote daemon."""

from __future__ import annotations

from typing import Literal

__all__ = ["Make"]

Make = Literal["add"]
"""The actions over remote daemons that make a record where there was none.
Snake case on the wire: `"add"`.

- `add`: Record a remote daemon, as `daemons.add` does."""
