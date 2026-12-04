"""Performing a volume FUSE serve: the exchange, rather than the
description of it.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in. The served scope's
handle, how it ends and what an ask on it cannot do are the provider
scope's own: a daemon's FUSE serve scope and a provider's share their
channels byte for byte."""

from typing import TypeAlias

from diverge_sdk._lazy import submodules
from diverge_sdk.provider.endpoints.volumes.fuse_serve.client.execute import AskError as _AskError
from diverge_sdk.provider.endpoints.volumes.fuse_serve.client.execute import End as _End
from diverge_sdk.provider.endpoints.volumes.fuse_serve.client.execute import ExecuteHandle as _ExecuteHandle

from .error import *  # noqa: F403
from .execute import *  # noqa: F403

ExecuteHandle = _ExecuteHandle
"""The served scope, held: the provider scope's own handle. See
`provider.endpoints.volumes.fuse_serve.client.execute.ExecuteHandle`."""

End: TypeAlias = _End
"""How a served scope ended: the provider scope's own."""

AskError = _AskError
"""An ask a served scope could not carry: the provider scope's own."""

__getattr__, __dir__ = submodules(__name__, ())
