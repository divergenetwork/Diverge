"""The merge response: `Frame`, what happened and how it ended; `Merged`,
the image made; and a push's `Blob` and `Added`, which a merge tells
as a push does."""

from diverge_sdk._lazy import submodules

from diverge_sdk.daemon.endpoints.images.publish.server.response.merged import Merged as Merged

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
