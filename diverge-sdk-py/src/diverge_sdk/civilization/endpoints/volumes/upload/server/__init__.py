"""The server side of an upload: what the civilization sends.

`channel_request` is what the civilization opens on the scope, once per
file: the ask for that file's content. `response` is the one answer on
channel `0`, once every content channel has finished."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_request", "response",))
