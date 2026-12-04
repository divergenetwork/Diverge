"""The server side of a container FUSE serve: what the provider sends.

`response` is what comes back on channel `0`: that the subtree is
served, or why not, and the finish when the caller cancels or the
container ends. `channel_response` answers each ask the caller opens,
with that ask's own frame from the shared vocabulary, and each tree the
caller opens with a filetree stream.

There is no `channel_request`: the provider opens no channel on a
serve. It answers.

# And a way to answer it

The provider crate's `handle` performs the exchange rather than
describing it: handed the `ScopeHandle` a `Session` yielded, whose
caller it is, and the `Directory`, it finds the container, opens the
proxy's own FUSE serve of the subtree, and relays every ask and every
tree until the cancel."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_response as channel_response,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_response", "response"))
