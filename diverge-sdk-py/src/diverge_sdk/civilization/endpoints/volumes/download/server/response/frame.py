"""What a server's response frame carries for a download."""

from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict, TypeAdapter, field_serializer

from diverge_sdk._model import Strict
from diverge_sdk.civilization.download import chunk as download
from diverge_sdk.civilization.download.chunk import Chunk, ChunkJson
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ChunkVariant", "ErrorVariant", "encode", "decode"]


class ChunkVariant(Strict):
    """One piece of one file, with its path. Tag `0`. As JSON, the chunk
    by its path and its size (`ChunkJson`), never its bytes."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    chunk: Chunk

    @field_serializer("chunk")
    def _chunk(self, chunk: Chunk) -> ChunkJson:
        return chunk.json_form()


class ErrorVariant(Strict):
    """A failure. Tag `4`.

    See `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = ChunkVariant | Literal["not_found"] | Literal["held"] | Literal["forbidden"] | ErrorVariant
"""A download's answer: one chunk, nothing is the one named, the volume
held, forbidden, or a failure.

A download is a stream: zero or more chunks, each one piece of one
file with the file's path — see `Chunk` for the order and what a path
is relative to — then the finish; or exactly one `NotFound`, then the
finish; or exactly one `Held`, then the finish; or exactly one
`Forbidden`, then the finish; or chunks and then exactly one error,
then the finish. A payload leads with one byte saying which — `0` for
`Chunk`, `1` for `NotFound`, `2` for `Held`, `3` for `Forbidden`, `4`
for `Error` — and the rest is that variant's own bytes: the chunk as
`Chunk` lays it out, nothing for the next three, the error's JSON for
the last.

# A finish with nothing is an answer

A directory with no file in it: a scope that finishes with no response
before it is that answer, not a failure. A zero-byte file is one
chunk, never nothing. `NotFound` and `Held` are ANSWERS: no volume is
the one named, or nothing is at the path, or a running container has
the volume or another download, upload or transfer is on it, and
nothing was sent; a held volume is asked about again once it is free.
An `Error` is a failure: the civilization could not read, or could not go on
reading, in its own words. Chunks sent before the failure precede the
error; none follow it, and what was sent is not whole.

# Forbidden

`Forbidden` is an answer every endpoint has: the account the request
is served for — the connection's — or the tool the request came from
holds no grant allowing what the request asks over what it names, and
nothing changed. Where the answer is a stream it comes as an error
does: exactly one, with nothing before it, then the finish. Nothing is
retried. See `grant`.

# As JSON

The variant, snake case, over its payload, a chunk by its path and
its size (`FRAME`)."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

CHUNK = 0
NOT_FOUND = 1
HELD = 2
FORBIDDEN = 3
ERROR = 4


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own bytes: the chunk as
    `civilization.download.Chunk` lays it out, nothing for a bare answer, the
    error's JSON for a failure."""
    if isinstance(frame, ChunkVariant):
        return tagged(CHUNK, download.encode(frame.chunk))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "not_found":
        return tagged(NOT_FOUND)
    if frame == "held":
        return tagged(HELD)
    return tagged(FORBIDDEN)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own bytes,
    read as what the tag promised. A chunk that will not read is the
    `body` error, the `ChunkError` its cause."""
    tag, rest = split_tag(data)
    if tag == CHUNK:
        try:
            return ChunkVariant(chunk=download.decode(rest))
        except download.ChunkError as cause:
            raise DecodeError("body") from cause
    if tag == NOT_FOUND:
        return "not_found"
    if tag == HELD:
        return "held"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
