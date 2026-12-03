"""What is done with the events."""

from __future__ import annotations

from typing import Literal

__all__ = ["Action"]

Action = Literal["list"]
"""The actions over the events, each the endpoint of the same name under
`events`. Snake case on the wire: `"list"`.

- `list`: List the events, narrowed, and keep the list."""
