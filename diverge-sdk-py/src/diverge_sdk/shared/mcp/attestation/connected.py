"""The agent a connect is held for."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Strict

__all__ = ["ConnectedAgent"]


class ConnectedAgent(Strict):
    """An agent of an account's, as that account names it to the daemon
    that serves it a `tools connect` (`daemon.endpoints.tools.connect`):
    by its template and its index on the account's own daemon. One JSON
    object, `{"template":...,"index":...}`. The rules:

    1. **The account's word.** The daemon that serves the connect knows
       none of the account's agents: it keeps what the connect's request
       stated, and vouches for none of it. What it vouches for is the
       account, whose identity the handshake established.
    2. **Template and index, and no name.** The two never change for an
       agent, so they name it for as long as it is. A name may change,
       and may be given to another.
    3. **For the scope's life.** A connect states it once, as it opens,
       and it is that scope's from then on."""

    template: str
    """The template the agent was made from, by id."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Its number among the agents its daemon made from that
    template."""
