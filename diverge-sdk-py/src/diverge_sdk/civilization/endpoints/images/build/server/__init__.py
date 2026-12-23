"""The server side of an image build: what the civilization sends.

`response` is the whole of it. The civilization relays the build's output as
it comes and answers how it ended; it opens no channels of its own for
this, so there is no `request` here."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("response",))
