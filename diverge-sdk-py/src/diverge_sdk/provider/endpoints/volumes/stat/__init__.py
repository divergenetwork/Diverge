"""Examining one volume.

`list` says which volumes exist; this says what is in one. A caller
names a volume and gets the listing's record back with two more fields
on top: how much of it is used, and the hash of its content. Each costs
a walk of the volume, which is why the listing leaves them out: a
caller pays for them here, one volume at a time. Split by who SENDS, as
everywhere else: the ask is in `client`, the answer in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
