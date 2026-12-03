"""What brings agents into being."""

from __future__ import annotations

from typing import Literal

__all__ = ["Make"]

Make = Literal["create"]
"""The actions over agents that make one where there was none, which a
grant holds or does not and judges by nothing else. Snake case on the
wire: `"create"`.

- `create`: Create an agent, as `agents.create` does."""
