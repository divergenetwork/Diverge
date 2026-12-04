"""The server side of a serve: what the proxy sends.

`response` is what comes back on channel `0`: that the subtree is
served, or why not, and the finish when the server cancels.
`channel_response` answers each ask the server opens, with that ask's
own frame from the shared vocabulary, and each tree the server opens
with a filetree stream.

There is no `channel_request`, because the proxy opens no channel on a
FUSE serve. It answers."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_response as channel_response,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_response", "response"))
