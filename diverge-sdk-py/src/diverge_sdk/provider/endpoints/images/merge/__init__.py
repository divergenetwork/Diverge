"""Making one image of the platforms of several.

A caller names images it holds in its Store and, for each, the platforms
to take from it; the provider writes one new image, an index whose
entries are exactly the platforms named, each the platform's own image
as its source holds it. Its sources are as they were, and no layer is
copied. Split by who SENDS: the question is in `client`, the answer in
`server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
