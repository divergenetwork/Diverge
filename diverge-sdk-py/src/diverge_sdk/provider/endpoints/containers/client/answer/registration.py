"""The container's registration, served by the caller: its dependencies
deployed, its permissions held."""

from __future__ import annotations

from diverge_sdk.provider.client.registrar import Registrar
from diverge_sdk.shared.containers.dependencies.template import Template
from diverge_sdk.shared.containers.registration.response import frame as response
from diverge_sdk.shared.permission.grant import Grant
from diverge_sdk.wire.client.handle import Handle

from ..encoders import encoded
from .send import finish, respond

__all__ = ["registration"]


async def registration(
    handle: Handle,
    scope: int,
    channel: int,
    id: str,
    dependencies: list[Template],
    permissions: list[Grant],
    registrar: Registrar,
) -> None:
    """One frame, deployed or the caller's refusal, then the finish. A
    registrar that raises refuses with its words."""
    try:
        frame = await registrar.register(id, dependencies, permissions)
    except Exception as error:
        frame = response.ErrorVariant(error=str(error))
    await respond(handle, scope, channel, encoded(response.encode, frame))
    await finish(handle, scope, channel)
