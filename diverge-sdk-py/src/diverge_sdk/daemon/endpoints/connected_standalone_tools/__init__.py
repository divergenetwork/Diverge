"""Connected standalone tools: another daemon's standalone tools, held
here on their own record, and names, for this daemon's agents.

A connected tool is a standalone tool another daemon holds and runs,
that this daemon holds under a name of the caller's choosing. A `create`
names it by a record of that daemon, a route beyond it, and the tool as
that daemon names it, and the daemon reaches it over that daemon's
`standalone_tools.connect`, which carries the tool's MCP exchanges and
nothing else; it never runs it, starts it or stops it. Its image, its
limits, its mounts, its files, its commands, its terminal, its frontend
and its API are the other daemon's, and no request here reaches them.

What a connected tool is FOR is being attached to agents, exactly as a
standalone tool is (`attach_agent_instance`, `attach_agent_template`,
`detach_agent_instance`, `detach_agent_template`). The daemon holds at
most one connect on it, as a lazy standalone tool's container is held;
whether the connect is held is the tool's `deployed` in a `list`.

`create` holds another daemon's tool under a name; `edit` changes its
name; `delete` removes one attached nowhere; `get` answers one as a list
would; `list` lists them, narrowed; `tag` and `untag` change its tags.
Every request names the tool by a `reference.ConnectedStandaloneTool`:
its name, or the daemon, the tool there and its index. `memory_usage`
and `disk_usage` ask how much one's container is using now: see
`daemon.usage`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        attach_agent_instance as attach_agent_instance,
        attach_agent_template as attach_agent_template,
        create as create,
        delete as delete,
        detach_agent_instance as detach_agent_instance,
        detach_agent_template as detach_agent_template,
        disk_usage as disk_usage,
        edit as edit,
        get as get,
        list as list,
        memory_usage as memory_usage,
        tag as tag,
        untag as untag,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('attach_agent_instance', 'attach_agent_template', 'create', 'delete', 'detach_agent_instance', 'detach_agent_template', 'disk_usage', 'edit', 'get', 'list', 'memory_usage', 'tag', 'untag', ))
