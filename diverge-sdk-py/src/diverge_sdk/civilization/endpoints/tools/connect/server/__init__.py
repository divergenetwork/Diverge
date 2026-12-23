"""The server side of a tools connect: what the civilization sends.
`response` is the one answer on the scope's main stream;
`channel_response` is what answers each channel the client opens;
`channel_request` is what the civilization opens itself, over a connect held
for an agent: a message the tool sends that agent, and the word that its
watch is wanted no more."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        channel_response as channel_response,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('channel_request', 'channel_response', 'response', ))
