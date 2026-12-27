"""What a container declared at registration, as the provider relays
it."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_empty
from diverge_sdk.wire.decode import parse
from diverge_sdk.wire.encode import json

from ...dependencies.template import Template

__all__ = ["Request", "encode", "decode"]


class Request(Model):
    """The dependencies, as the container's proxy answered `Begun` with them,
    and the run's id.

    Borrowed where the provider encodes it - both are the `Begun`'s
    for the run's life, see the agents begin's
    `Registered`
    and the tools begin's
    `Registered`
    - and owned where the caller decodes it."""

    id: str
    """The run's id: the one the `Id` response carries after the
    registration, told here first so that the caller knows the run by it before
    the id is answered. The provider has entered the container among those it
    runs
    by the time it asks."""
    dependencies: list[Template] = Field(default_factory=list[Template], exclude_if=is_empty)
    """The dependencies, in the order the program declared them. Absent
    when empty, which a tool container's always is."""


def encode(request: Request) -> bytes:
    """Its JSON, and nothing in front of it. The tag that says which
    request this is belongs to whichever frame carries it."""
    return json(request)


def decode(data: bytes) -> Request:
    """The request out of its JSON."""
    return parse(Request, data)
