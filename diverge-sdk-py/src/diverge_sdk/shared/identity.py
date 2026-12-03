"""Who a party is."""

from __future__ import annotations

from diverge_sdk._model import Model

__all__ = ["Identity"]


class Identity(Model):
    """A party's identity: the `(issuer, subject)` its token
    establishes (a daemon's account, a provider, a daemon a provider
    serves). The handshake's `Peer`, by the name the endpoints use for
    it. On the wire, `{"issuer":...,"subject":...}`."""

    model_config = {**Model.model_config, "frozen": True}

    issuer: str
    """The token's `iss`."""
    subject: str
    """The token's `sub`."""

    def __str__(self) -> str:
        return f"`{self.subject}` at `{self.issuer}`"
