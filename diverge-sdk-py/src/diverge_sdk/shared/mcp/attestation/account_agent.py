"""An agent an account holds on the civilization that serves it."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Strict
from diverge_sdk.shared.identity import Identity

__all__ = ["AccountAgent"]


class AccountAgent(Strict):
    """An agent of another civilization's, as an account holds it on the civilization
    it reaches (see `civilization.endpoints.accounts.agents`): by the identity
    of the civilization the agent is of, and the agent's template and index
    there. One JSON object,
    `{"civilization_issuer":...,"civilization_subject":...,"template":...,"index":...}`.
    The rules:

    1. **Four members, and nothing else.** Together they are the agent's
       id among the agents one account holds. A member that is not one
       of the four does not decode.
    2. **Template and index, and no name.** The two never change for an
       agent, so they name it for as long as it is. A name may change,
       and may be given to another.
    3. **The account's word.** The civilization that holds the record knows
       nothing of the agent but these four, which the account stated
       when it made the record: it vouches for the account, whose
       identity the handshake established, and for none of them."""

    civilization_issuer: str
    """The issuer of the identity of the civilization the agent is of."""
    civilization_subject: str
    """The subject of that identity."""
    template: str
    """The template the agent was made from on that civilization, by id."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Its number among the agents that civilization made from that
    template."""

    def civilization(self) -> Identity:
        """The civilization the agent is of, as an identity."""
        return Identity(issuer=self.civilization_issuer, subject=self.civilization_subject)
