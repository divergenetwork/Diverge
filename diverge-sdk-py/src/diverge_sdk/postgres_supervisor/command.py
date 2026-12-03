"""What comes in on the supervisor's stdin."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Model

__all__ = ["Shutdown", "Command", "COMMAND"]


class Shutdown(Model):
    """Stop the postmaster cleanly -- a fast stop, waited for -- and exit
    with success. `{"type":"shutdown"}`."""

    type: Literal["shutdown"] = "shutdown"


Command = Shutdown
"""One line of the supervisor's stdin: an object with a `type`, and
`shutdown` is the one type there is. The Rust's internally tagged
enum of one variant."""

COMMAND: TypeAdapter[Command] = TypeAdapter(Command)
