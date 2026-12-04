"""Reading one file out of the container.

Split by who SENDS: the path goes in `client`, the bytes come back in
`server`. The server names one file; the proxy answers its bytes in
pieces and finishes, or an error last. One question, one stream back,
and no channel on either side."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
