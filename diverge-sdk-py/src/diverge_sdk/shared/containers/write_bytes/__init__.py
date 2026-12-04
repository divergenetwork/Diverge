"""Asking for a write's content, and streaming it.

The second half of a write, and the one that travels the other way.
A provider opens a channel with a `request::Request` quoting the
write id it wants content for, and the client streams
`response::Frame`s back until it finishes the channel.

See `write_path` for why the content is
collected this way round rather than pushed with the destination.

# Piping a read into a write

Which is the expected use, and it works without buffering. A
`read` body arrives as one frame and goes out as one
`response::Frame`. No acknowledgement per chunk, no length either
end has to know in advance, and a consumer holds one frame at a
time however large the file is.
"""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        request as request,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('request', 'response', ))
