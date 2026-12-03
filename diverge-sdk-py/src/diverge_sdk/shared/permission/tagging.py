"""The two tagging actions."""

from __future__ import annotations

from typing import Literal

__all__ = ["Tagging"]

Tagging = Literal["tag", "untag"]
"""Putting tags on, or taking them off: the actions of a tagging grant,
the same two for every kind that carries tags. Snake case on the wire:
`"tag"` (put tags on, as the kind's `tag` endpoint does), `"untag"`
(take tags off, as the kind's `untag` endpoint does)."""
