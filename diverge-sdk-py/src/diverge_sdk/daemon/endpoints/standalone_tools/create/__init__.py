"""Creating a tool under a name.

One request, one answer. A client names the template (`templates`) a
tool is made from, the mounts and the provider that are the tool's own,
and the name it wants the tool held under; the daemon answers that the
tool is created, that the name is already in use, forbidden, or that it
failed, and the scope finishes. The tool's life is not this scope's: it
goes on after the finish, reached by its name, attached to agents by an
`attach_agent_instance` or an `attach_agent_template`, until a `delete`.
Nothing runs at a create.

Split by who SENDS, as everywhere else: the question is in `client`,
the answer in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('client', 'server', ))
