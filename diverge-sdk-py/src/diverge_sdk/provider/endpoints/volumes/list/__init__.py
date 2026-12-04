"""Listing the directories a provider offers, and keeping the listing.

One question with no parameters, and a stream kept open: every volume
the caller has, the word that the listing is whole, then every volume
created, edited or deleted after, until the caller cancels. Split by
who SENDS, as everywhere else: the question and the cancel are in
`client`, the answer in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
