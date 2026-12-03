"""The files and directories mounted live, from the caller's server."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from diverge_sdk.provider.client.fuse_server import FuseServer
from diverge_sdk.shared.containers.fuse.ack import frame as ack_frame
from diverge_sdk.shared.containers.fuse.ack.refused import Refused
from diverge_sdk.shared.containers.fuse.entry import Entry
from diverge_sdk.shared.containers.fuse.list.response import frame as list_response
from diverge_sdk.shared.containers.fuse.read.response import frame as read_response
from diverge_sdk.shared.containers.fuse.setattr.attrs import Attrs
from diverge_sdk.shared.containers.fuse.stat.response import frame as stat_response
from diverge_sdk.wire.client.handle import Handle

from ..encoders import encoded
from .send import finish, respond

__all__ = ["read", "write", "truncate", "setattr", "list", "remove", "rename", "mkdir", "stat"]


async def read(
    handle: Handle, scope: int, channel: int, id: str, path: str, offset: int, length: int, server: FuseServer
) -> None:
    """One frame (the piece, that there is no file, or the error) then the
    finish. A server that raises answers the error in its words."""
    frame: read_response.Frame
    try:
        piece = await server.read(id, path, offset, length)
        frame = "missing" if piece is None else read_response.Present(present=piece)
    except Exception as error:
        frame = read_response.ErrorVariant(error=str(error))
    await respond(handle, scope, channel, encoded(read_response.encode, frame))
    await finish(handle, scope, channel)


async def write(
    handle: Handle, scope: int, channel: int, id: str, path: str, offset: int, bytes: bytes, server: FuseServer
) -> None:
    """Ok, or why not, then the finish."""
    await _ack(handle, scope, channel, lambda: server.write(id, path, offset, bytes))


async def truncate(handle: Handle, scope: int, channel: int, id: str, path: str, size: int, server: FuseServer) -> None:
    """Ok, or why not, then the finish."""
    await _ack(handle, scope, channel, lambda: server.truncate(id, path, size))


async def setattr(handle: Handle, scope: int, channel: int, id: str, path: str, attrs: Attrs, server: FuseServer) -> None:
    """Ok, or why not, then the finish."""
    await _ack(handle, scope, channel, lambda: server.setattr(id, path, attrs))


async def list(handle: Handle, scope: int, channel: int, id: str, path: str, server: FuseServer) -> None:
    """One frame (the entries, that there is no such directory, or the
    error) then the finish."""
    frame: list_response.Frame
    try:
        listed = await server.list(id, path)
        frame = (
            "missing"
            if listed is None
            else list_response.Entries(entries=[Entry(name=entry.name, kind=entry.kind) for entry in listed])
        )
    except Exception as error:
        frame = list_response.ErrorVariant(error=str(error))
    await respond(handle, scope, channel, encoded(list_response.encode, frame))
    await finish(handle, scope, channel)


async def remove(handle: Handle, scope: int, channel: int, id: str, path: str, server: FuseServer) -> None:
    """Ok, or why not, then the finish."""
    await _ack(handle, scope, channel, lambda: server.remove(id, path))


async def rename(handle: Handle, scope: int, channel: int, id: str, from_: str, to: str, server: FuseServer) -> None:
    """Ok, or why not, then the finish."""
    await _ack(handle, scope, channel, lambda: server.rename(id, from_, to))


async def mkdir(handle: Handle, scope: int, channel: int, id: str, path: str, server: FuseServer) -> None:
    """Ok, or why not, then the finish."""
    await _ack(handle, scope, channel, lambda: server.mkdir(id, path))


async def stat(handle: Handle, scope: int, channel: int, id: str, path: str, server: FuseServer) -> None:
    """One frame (the attributes, that there is nothing there, or the
    error) then the finish."""
    frame: stat_response.Frame
    try:
        found = await server.stat(id, path)
        frame = "missing" if found is None else stat_response.Present(present=found)
    except Exception as error:
        frame = stat_response.ErrorVariant(error=str(error))
    await respond(handle, scope, channel, encoded(stat_response.encode, frame))
    await finish(handle, scope, channel)


async def _ack(handle: Handle, scope: int, channel: int, change: Callable[[], Awaitable[Refused | None]]) -> None:
    """The one-frame answer every mutation shares: ok, read only, or the
    error, then the finish. A server that raises refuses with its words."""
    frame: ack_frame.Frame
    try:
        refused = await change()
        frame = "ok" if refused is None else refused
    except Exception as error:
        frame = ack_frame.ErrorVariant(error=str(error))
    await respond(handle, scope, channel, encoded(ack_frame.encode, frame))
    await finish(handle, scope, channel)
