"""An agent an account holds on the daemon that serves it."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Strict
from diverge_sdk.shared.identity import Identity

__all__ = ["AccountAgent"]


class AccountAgent(Strict):
    """An agent of another daemon's, as an account holds it on the daemon
    it reaches (see `daemon.endpoints.accounts.agents`): by the identity
    of the daemon the agent is of, and the agent's template and index
    there. One JSON object,
    `{"daemon_issuer":...,"daemon_subject":...,"template":...,"index":...}`.
    The rules:

    1. **Four members, and nothing else.** Together they are the agent's
       id among the agents one account holds. A member that is not one
       of the four does not decode.
    2. **Template and index, and no name.** The two never change for an
       agent, so they name it for as long as it is. A name may change,
       and may be given to another.
    3. **The account's word.** The daemon that holds the record knows
       nothing of the agent but these four, which the account stated
       when it made the record: it vouches for the account, whose
       identity the handshake established, and for none of them."""

    daemon_issuer: str
    """The issuer of the identity of the daemon the agent is of."""
    daemon_subject: str
    """The subject of that identity."""
    template: str
    """The template the agent was made from on that daemon, by id."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Its number among the agents that daemon made from that
    template."""

    def daemon(self) -> Identity:
        """The daemon the agent is of, as an identity."""
        return Identity(issuer=self.daemon_issuer, subject=self.daemon_subject)
