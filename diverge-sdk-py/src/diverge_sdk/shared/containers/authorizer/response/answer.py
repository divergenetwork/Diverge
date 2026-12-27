"""The program's answer."""

from __future__ import annotations

from pydantic import StrictBool

from diverge_sdk._model import Model

__all__ = ["Answer"]


class Answer(Model):
    """What the program says: `{"authorized":true}` or
    `{"authorized":false}`. The body of its `2xx`."""

    authorized: StrictBool
    """Whether the request may be served."""
