"""Performing an API request.

Only the opening is this endpoint's own: the handle that writes the
body and the stream that reads the answer are the `frontend` request's,
since the two carry the same input and the same output."""

from diverge_sdk._lazy import submodules

from diverge_sdk.container_proxy.outside.endpoints.frontend.client.execute import (
    ExecuteError as ExecuteError,
    ExecuteErrorKind as ExecuteErrorKind,
    ExecuteHandle as ExecuteHandle,
    ExecuteStream as ExecuteStream,
    ExecuteStreamError as ExecuteStreamError,
    ExecuteStreamErrorKind as ExecuteStreamErrorKind,
)

from .execute import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
