"""Building an image on the provider, from a Containerfile.

A caller hands the Containerfile, and names the directory of one of its
volumes as the build's context if the Containerfile copies from one;
the provider builds, saying what its build tool says as it goes, and
the image lands in the caller's Store under its manifest digest. Split
by who SENDS: the question is in `client`, the answer in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
