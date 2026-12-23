"""Creating a volume on a provider. One request, one answer. A client
names a provider, a name, a size and a mode; the civilization asks the
provider for the volume, and answers that it exists, that no provider
is the one named, that the name is a volume's on that provider
already, that the provider cannot reserve that many bytes, forbidden,
or that it failed, and the scope finishes. The volume is the
provider's from then on, and outlives every container and connection;
only a `delete` ends it.

Split by who SENDS, as everywhere else. A client asks — so the
question is in `client` — and the civilization answers, so the answer is in
`server`. Neither side holds both halves of the exchange."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server",))
