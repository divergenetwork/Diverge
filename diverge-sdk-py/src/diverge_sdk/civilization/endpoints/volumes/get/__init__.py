"""Getting one volume. One request, one answer. A client names a volume;
the civilization answers with it as a list would report it, that no volume
is the one named, forbidden, or that it failed, and the scope
finishes. What a listing does not say — how much of the volume is
used, the hash of its content — a `stat` does.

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
