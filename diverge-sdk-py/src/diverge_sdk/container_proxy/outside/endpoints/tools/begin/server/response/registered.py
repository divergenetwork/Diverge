"""What the container's program declared when it registered."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_empty
from diverge_sdk.shared.permission.grant import Grant

__all__ = ["Registered"]


class Registered(Model):
    """The program's answer to its registration, as `Begun` carries it:
    the permissions it holds over the daemon, the container's for its
    life. A tool container declares no dependencies: a list its program
    answers with is ignored by the proxy, and none rides here. The
    provider carries them to the caller in one `registration` ask when
    there is at least one, and reads nothing of them."""

    permissions: list[Grant] = Field(default_factory=list[Grant], exclude_if=is_empty)
    """What the program may ask of the daemon, as grants, in the order it
    declared them: see `shared.permission.Grant`. Absent when empty."""
