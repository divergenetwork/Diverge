"""What a server's response frame carries for a connect."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Model, Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.containers.request.image import Image
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "FRAME", "Told", "Connected", "ErrorVariant", "encode", "decode"]


class Told(Model):
    """What follows the `connected` tag, as JSON: what the connecting
    civilization cannot see of the tool, since the civilization that answers ran its
    container and the connecting civilization did not: the image the container
    was made from, the template the tool was made from, and the name the
    tool's MCP server gives itself. The connecting civilization attests the
    first two on everything the tool answers its agents, as its own
    stamp of the tool (see `shared.mcp.attestation`), in place of
    whatever the answering civilization stamped, and merges the tool's list
    into its agents' under the third, folded: see
    `shared.mcp.prefix.fold`. The tool's mode is not told: a connecting
    civilization holds a lazy tool and an eager one the same way, and does not
    need to know which it holds."""

    image: Image
    """The image the tool's container was made from."""
    template: str
    """The template the tool was made from, by id."""
    name: str
    """The name the tool's MCP server gives itself: its
    `serverInfo.name`, as the tool's run told it."""


class Connected(Strict):
    """The tool is connected: its container ran to tell this, and its
    channels answer. Tag `0`, once, first, then
    `{"image":...,"template":...,"name":...}`."""

    connected: Told


class ErrorVariant(Strict):
    """A failure: the civilization could not serve the tool, for whatever
    reason it knows (a container that would not start). Tag `3`. See
    `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = Connected | Literal["not_found", "not_attached", "forbidden"] | ErrorVariant
"""A connect's answer: the tool is connected, no tool is the one named,
the agent named does not have it attached, forbidden, or a failure.

`connected` is first and once, and the scope stays open after it for
the channels; the finish is the client's disconnect, or the client's
connection ending. The tool's run ending does not end the scope. Or the
scope is exactly one `not_found`, `not_attached`, `forbidden` or
`error`, then the finish. A payload leads with one byte saying which
(`0` connected, `1` not_found, `2` forbidden, `3` error, `4`
not_attached) and `connected` and the error carry JSON after it.
`not_found` is an ANSWER: the civilization looked, and no tool of the
caller's is the one named. `not_attached` is one too: the agent named
is none the account holds with this tool attached (see
`civilization.endpoints.accounts.agents`); nothing changed. `forbidden` is an answer every
endpoint has: see `civilization.grant`. As JSON:
`{"connected":{"image":...,"template":...,"name":...}}`,
`"not_found"`, `{"error":...}`; the wire is the tag byte and the
payload, never this."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

CONNECTED = 0
NOT_FOUND = 1
FORBIDDEN = 2
ERROR = 3
NOT_ATTACHED = 4


def encode(frame: Frame) -> bytes:
    """A tag, then what `connected` tells, or the error's JSON."""
    if isinstance(frame, Connected):
        return tagged(CONNECTED, json(frame.connected))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged({"not_found": NOT_FOUND, "not_attached": NOT_ATTACHED, "forbidden": FORBIDDEN}[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == CONNECTED:
        return Connected(connected=parse(Told, rest))
    if tag == NOT_FOUND:
        return "not_found"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == NOT_ATTACHED:
        return "not_attached"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
