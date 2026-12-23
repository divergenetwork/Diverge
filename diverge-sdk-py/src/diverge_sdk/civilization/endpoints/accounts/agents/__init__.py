"""The agents an account holds: another civilization's agents, which the
account reaches this civilization's tools for.

An account (most often another civilization, which dialled this one as an
account of this one's) holds agents here, each a record of one agent of
a civilization's, named by exactly four members: the identity of the civilization
the agent is of, `civilization_issuer` and `civilization_subject`, and the agent's
`template` and `index` there, an `AccountAgent`
(`shared.mcp.attestation.AccountAgent`). The four are the agent's id
among the agents one account holds. The rules:

1. **Held by identity.** The records are kept by the identity that holds
   them, so an administrator holds agents as an account does. An
   account's are deleted with the account.
2. **A lease of seven days.** A record lasts seven days from its
   `create` or its last `renew`; one not renewed by then is deleted, as
   `delete` deletes it. A create of a record held already renews it.
3. **Tools are attached.** `attach` and `detach` change the tools
   attached to a record. A tool attached is had, as a tool an agent
   lists is, and is the only tool a `tools connect`
   (`civilization.endpoints.tools.connect`) for that agent may name. Attaching
   holds no lazy tool running.
4. **A connect is for one.** Every connect names a record the connecting
   account holds, with the tool attached; the tool is told it on every
   call, and may ask that agent something with `agents message`
   (`civilization.endpoints.agents.message`).
5. **Taking one away ends its connects.** A detach, a delete, or a lease
   running out ends every connect held for the agent on the tools it
   loses. A detach or a delete is refused while a connect for the agent
   holds the tool.
6. **Any account, by grant.** Each request names the account that holds
   the record, or none for the account the request is served for, and is
   judged by the accounts grant over that account: its `agents_...`
   actions.

The agent's own civilization keeps these records in step with its agents: see
`civilization.endpoints.agents`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .lease import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        attach as attach,
        create as create,
        delete as delete,
        detach as detach,
        get as get,
        list as list,
        renew as renew,
        tag as tag,
        untag as untag,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('attach', 'create', 'delete', 'detach', 'get', 'list', 'renew', 'tag', 'untag', ))
