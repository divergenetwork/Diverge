"""The account whose agent a message is for."""

from __future__ import annotations

from pydantic import ConfigDict, Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.shared.identity import Identity
from diverge_sdk.shared.via import Via

__all__ = ["Account"]


class Account(Model):
    """The account another daemon's agent is of, named as the caller
    attestation names a client: its identity, and whom it asks for —
    `{"issuer":...,"subject":...}`, with `"via":[...]` beside them where
    the connect held for the agent came with one. A connect that came
    through other daemons is read as the last one's, each having added
    the client it relayed for (see `Via`), so two agents with the same
    template and index behind one account are two agents where their
    `via` differ. Absent and empty are one `via`."""

    model_config = ConfigDict(frozen=True)

    issuer: str
    """The account's identity: its issuer."""
    subject: str
    """The account's identity: its subject."""
    via: Via | None = Field(default=None, exclude_if=is_none)
    """Whom the account asks for: see `Via`. Absent, itself."""

    @property
    def identity(self) -> Identity:
        """The account's identity."""
        return Identity(issuer=self.issuer, subject=self.subject)

    def chain(self) -> list[Identity]:
        """The clients the account asks for, furthest first: none where
        `via` is absent."""
        return list(self.via or [])
