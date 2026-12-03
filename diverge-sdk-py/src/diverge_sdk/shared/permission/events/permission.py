"""One grant's worth over the events."""

from __future__ import annotations

from .action import Action

__all__ = ["Permission"]

Permission = list[Action]
"""The actions held over the events, a bare array on the wire: `["list"]`.
There is one of it, so there is no `within`; an action is held or it is
not."""
