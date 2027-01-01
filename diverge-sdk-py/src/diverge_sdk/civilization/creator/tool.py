"""A tool as a creator."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.civilization.key.owner import Owner

__all__ = ["Tool"]


class Tool(Model):
    """A tool of the client's that made something, named once and for
    all by the template it was made from and whose it is: see
    `key.Tool`. Its members sit beside the creator's own
    `type`: `{"type":"tool","template":...,"owner":...}`."""

    template: str
    """The tool template the tool was made from, by id."""
    owner: Owner
    """Whose the tool is: see `key.Owner`."""
