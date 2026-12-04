"""The server side of a read: what the proxy sends.

`response` is the whole of it: pieces, then the finish, or an error
last.

There is no `channel_request`. The proxy opens no channels of its own to
answer a read; it has everything it needs from the path. And no
`channel_response`, because the server opens none for it to answer."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("response",))
