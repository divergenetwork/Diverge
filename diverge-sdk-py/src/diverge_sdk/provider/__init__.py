"""The provider protocol: what a caller asks a provider for, and what
comes back.

The Rust module this mirrors is the protocol's normative artifact: its
types are the protocol, and prose documents what a provider must
satisfy. `endpoints` is the request vocabulary (the scopes a caller
opens, each with what it sends and what comes back) over the `wire` and
the `shared` shapes. `client` is what a caller supplies while a
container runs: the answerers a provider asks for the things that live
with the caller. The provider's half, the dispatch in front of every
endpoint's handler, is the `diverge-provider` crate's, built on these
frames and on `wire.server`.
"""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

__all__ = ["LOCK_FILE"]

LOCK_FILE = "provider.lock"
"""The file under a provider's root (its configuration directory) that
a running provider holds locked for its life, with its process id
inside: one provider per root, a second start refused at once, and the
lock let go by the kernel when the holder dies. The one fact of a
provider's own configuration this SDK names, so a client that starts or
stops a provider finds the file where the provider does; see
`file_lock`."""

if TYPE_CHECKING:
    from . import (
        client as client,
        endpoints as endpoints,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "endpoints"))
