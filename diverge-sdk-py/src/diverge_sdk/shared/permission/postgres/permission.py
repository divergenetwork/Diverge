"""One grant's worth over the database."""

from __future__ import annotations

from .action import Action

__all__ = ["Permission"]

Permission = list[Action]
"""The actions held over the database, a bare array on the wire:
`["get","list"]`. There is one of it, so there is no `within`; an action
is held or it is not."""
