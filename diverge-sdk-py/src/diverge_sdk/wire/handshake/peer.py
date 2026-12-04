"""The other end, verified."""

from __future__ import annotations

from pydantic import ConfigDict

from diverge_sdk._model import Model

__all__ = ["Peer"]


class Peer(Model):
    """The identity the other end's token established: its issuer and its
    subject, as its `Authenticator` verified them. The one identity of
    every party: a daemon's account, a provider a daemon is connected
    to, a daemon a provider serves. On the wire, as JSON,
    `{"issuer": ..., "subject": ...}`."""

    model_config = ConfigDict(frozen=True)

    issuer: str
    """The token's `iss`."""
    subject: str
    """The token's `sub`."""

    def __str__(self) -> str:
        return f"`{self.subject}` at `{self.issuer}`"
