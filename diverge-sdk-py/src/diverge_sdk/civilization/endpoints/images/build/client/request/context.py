"""The directory a build reads from."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Strict, is_empty

__all__ = ["Context"]


class Context(Strict):
    """A directory of one volume on the build's provider, as the context of
    the build: what the Containerfile's `COPY` and `ADD` resolve against.
    The build reads it and writes nothing into it. It is the provider's
    `Context`, the volume named as the civilization lists it.

    The volume is on the provider the request names, since a build reads
    where it runs. The path is components into the volume: no component
    means "up", so a context cannot reach outside its volume."""

    volume: str
    """The volume, by its name on the build's provider."""
    path: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """How far into the volume the context is, as path components. Absent or
    empty, the volume itself."""
