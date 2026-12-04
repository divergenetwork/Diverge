"""Asking a provider what it is: its version, and what it does.

One question, one answer, and the smallest exchange in this
specification, shared only with `capacity`, shaped the same: a client
asks, a provider says the revision of the specification it implements
and the capabilities it holds out, and the scope finishes.

It is the one thing askable before anything else is known. Every other
scope assumes something; this assumes only that the connection carries
frames. So it is what a client asks first when it does not yet know
what it is talking to: the version says which specification the far
end speaks, and the `Capabilities` say which of its requests the far
end serves, so that a caller composes nothing the answer has already
refused.

Split by who SENDS, as everywhere else: the question is in `client`,
the answer in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
