"""The account whose agent a message is for, and the agent as named."""

from __future__ import annotations

from typing import Annotated

from pydantic import ConfigDict, Field, TypeAdapter

from diverge_sdk._model import Model
from diverge_sdk.civilization import reference
from diverge_sdk.shared.identity import Identity
from diverge_sdk.shared.mcp.attestation.account_agent import AccountAgent

__all__ = ["Account", "Recipient", "RECIPIENT"]


class Account(Model):
    """The account another civilization's agent is held by, named as the caller
    attestation names a client: its identity, `{"issuer":...,"subject":...}`."""

    model_config = ConfigDict(frozen=True)

    issuer: str
    """The account's identity: its issuer."""
    subject: str
    """The account's identity: its subject."""

    @property
    def identity(self) -> Identity:
        """The account's identity."""
        return Identity(issuer=self.issuer, subject=self.subject)


Recipient = Annotated[AccountAgent | reference.Agent, Field(union_mode="left_to_right")]
"""The agent a message is for, as the request names it: one of this
civilization's, by a `reference.Agent`, or (beside an `Account`) one that
account holds here, by the four members of an `AccountAgent`. Untagged
JSON: the four-member object is read first (the Rust's `Held`), then
`{"name":...}` or `{"template":...,"index":...}` (the Rust's `Here`),
and an object that is neither does not decode."""

RECIPIENT: TypeAdapter[AccountAgent | reference.AgentName | reference.AgentTemplateIndex] = TypeAdapter(Recipient)
