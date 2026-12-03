"""An error a run answered with, as the log keeps it."""

from __future__ import annotations

from typing import Literal

from diverge_sdk._model import Model
from diverge_sdk.shared import error as shared_error

__all__ = ["Error", "ErrorType"]

ErrorType = Literal["error"]
"""`Error`'s discriminator: always `error`."""


class Error(Model):
    """One error the log kept: `type` is the string `error`, and the
    error itself (the run that would not start, or the message the agent
    refused, in the words the daemon received) is whole under `error`.
    Kept under its own member rather than flattened so that nothing in
    it can be mistaken for the item's own `type`."""

    type: ErrorType = "error"
    """Always `error`."""
    error: shared_error.Error
    """The error, whole."""
