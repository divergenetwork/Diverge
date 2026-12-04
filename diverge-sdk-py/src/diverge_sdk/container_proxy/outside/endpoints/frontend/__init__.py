"""One HTTP request to the program's frontend, beneath `/frontend`.

The server opens it with the request's head and gets the program's
response (its head, then its body) until it ends or the server cancels
it; it sends the request's body on channels. The request, its answer and
its rules are `shared.containers.frontend`'s."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
