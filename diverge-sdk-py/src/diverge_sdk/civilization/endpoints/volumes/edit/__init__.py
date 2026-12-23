"""Changing a volume: a patch to how many bytes it reserves and its mode.
One request, one answer. A client names a volume and a patch — see
`patch` — to the two; the civilization asks the provider for what differs,
and answers that the volume is as the result states, that no volume is
the one named, that the provider cannot reserve that many bytes, that
the volume holds more than that, that it is held, forbidden, or that
it failed, and the scope finishes. Both at once is one edit: a size
the provider refuses changes the mode no more than the size. A
volume's name does not change: it is the handle, and a mount naming it
would name nothing.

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
