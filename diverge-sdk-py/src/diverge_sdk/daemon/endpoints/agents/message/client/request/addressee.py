"""Whom a message request is for, read without the rest of it."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.daemon import reference
from diverge_sdk.shared.identity import Identity
from diverge_sdk.shared.relay import Relay
from diverge_sdk.wire.decode import DecodeError, parse

from .frame import TAG

__all__ = ["Addressee"]


class Addressee(Model):
    """The three members of a message request that say whom it is for
    and where it is served, read off the request's payload with
    everything else in it skipped. What a daemon reads as a request
    arrives, to give the message its place in the order it came in (see
    "The order" in `daemon.endpoints.agents.message`) before anything is
    made of its content, which may be large. The rules:

    1. **The same members, read the same way** as the `Frame` reads
       them, so a payload this does not read is one the frame does not
       read either.
    2. **Nothing else is kept.** The message, its content and `watch`
       are passed over, not parsed."""

    agent: reference.Agent
    """The agent, as the request names it."""
    account: Identity | None = None
    """The account the agent is another daemon's agent of, when the
    request names one."""
    relay: Relay | None = None
    """The daemons the request is relayed along, when it names any."""

    @staticmethod
    def peek(payload: bytes) -> Addressee | None:
        """Whom the message request in `payload` is for: `None` for a
        payload that is no message request, or that does not read."""
        if not payload or payload[0] != TAG:
            return None
        try:
            return parse(Addressee, payload[1:])
        except DecodeError:
            return None
