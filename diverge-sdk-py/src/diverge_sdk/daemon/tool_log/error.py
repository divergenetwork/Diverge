"""An error the daemon met keeping a tool, as the tool's log keeps it."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.shared import error as shared_error

__all__ = ["Error"]


class Error(Model):
    """An error of the daemon's own, met keeping the tool: kept under
    its own member so nothing in it is mistaken for the item's `type`."""

    error: shared_error.Error
    """The error, whole."""
