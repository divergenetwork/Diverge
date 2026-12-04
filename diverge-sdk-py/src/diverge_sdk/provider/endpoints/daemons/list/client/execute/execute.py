"""Opening the scope."""

from __future__ import annotations

from diverge_sdk.provider.endpoints import _execute
from diverge_sdk.wire.client.handle import Handle

from ...server import response
from .. import request
from .cancel import Cancel
from .execute_stream import ExecuteStream, terminal

__all__ = ["execute"]


async def execute(handle: Handle, frame: request.Frame = None) -> tuple[ExecuteStream, Cancel]:
    """Ask the provider which connected identities are announced, and
    keep asking.

    Reads nothing before returning: the provider's first frame is the
    first identity added, the word that the listing is whole, or a
    refusal, and all of them are the stream's. The stream ends at the
    provider's finish, which follows the `Cancel` sent or the connection
    ending; a caller that wants the listing once reads to `listed` and
    stops. The provider opens no channel on a listing. A request that
    would not send is the `send` `OpenError`."""
    scope = await _execute.open(handle, request.encode(frame))
    return _execute.ExecuteStream(scope, response.decode, terminal), Cancel(handle, scope.scope)
