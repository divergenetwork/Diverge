"""An interactive shell in the container, on a terminal.

The server opens it at a size and gets the terminal's output until the
shell ends or the server cancels it; it writes stdin and resizes it on
channels, at any time. The shell, its streams and its rules are
`shared.containers.terminal`'s."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
