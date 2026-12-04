"""A tool container, from the proxy's side.

The image runs an MCP server, and the server reaches it through the
proxy: the arguments ride the begin, and the five exchanges `shared.mcp`
defines ride a channel each: the same exchanges a caller opens on the
provider, carried the last hop. `begin` is the one scope: it opens the
connection's work, and every one of those is a channel on it."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        begin as begin,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("begin",))
