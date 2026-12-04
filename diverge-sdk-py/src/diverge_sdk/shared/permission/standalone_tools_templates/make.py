"""What brings tool templates into being."""

from __future__ import annotations

from typing import Literal

__all__ = ["Make"]

Make = Literal["create"]
"""The actions over tool templates that make one where there was none,
which a grant holds or does not and judges by nothing else. Snake case
on the wire: `"create"`.

- `create`: Make a tool template, as `standalone_tools.templates.create` does."""
