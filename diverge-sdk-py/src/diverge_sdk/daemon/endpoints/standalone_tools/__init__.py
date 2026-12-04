"""Standalone tools: the MCP servers the daemon runs for its agents on
their own record, and names.

A tool is a tool container (an MCP server in a container, the provider
protocol's `containers.tools.run`) that the daemon holds under a name of
the caller's choosing. A `create` makes it from a template (`templates`)
with the provider it is pinned to and the mounts that are its own,
exactly as an agent is, and the daemon runs it. A tool another daemon
holds, reached over that daemon's `connect`, is no tool of this family:
it is held by `connected_standalone_tools`. What a tool is FOR is being
attached to agents: `attach_agent_instance` puts it among the MCP
servers the daemon answers one agent's tool calls with, and
`attach_agent_template` among every agent's of a template, under the
tool's name; `detach_agent_instance` and `detach_agent_template` take it
back the way it was put on.

One tool container runs however many agents a tool is attached to: it
is deployed by the first thing that uses it and undeployed
`idle_seconds` after the last thing that held it let go. An eager tool,
its image's `mode`, is held as well by the attachment itself. A tool is
active only while a call or a read it was asked is unanswered. A create
runs nothing.

`templates` holds what tools are made from; `create` makes a tool;
`edit` changes what one mounts; `delete` removes a tool attached
nowhere; `get` answers one as a list would; `list` lists them, narrowed;
`tag` and `untag` change a tool's tags; `connect` serves a tool to
another daemon; `filetree`, `download`, `upload` and `transfer` reach
its container's files; `exec` and `terminal` run in it; `frontend` sends
one HTTP request to the pages its program serves, and `api` one to the
API it serves. `memory_usage` and `disk_usage` ask how much memory, and
how much of its own disk, one's container is using now: see
`daemon.usage`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        api as api,
        attach_agent_instance as attach_agent_instance,
        attach_agent_template as attach_agent_template,
        connect as connect,
        create as create,
        delete as delete,
        detach_agent_instance as detach_agent_instance,
        detach_agent_template as detach_agent_template,
        disk_usage as disk_usage,
        download as download,
        edit as edit,
        exec as exec,
        filetree as filetree,
        frontend as frontend,
        get as get,
        list as list,
        memory_usage as memory_usage,
        tag as tag,
        templates as templates,
        terminal as terminal,
        transfer as transfer,
        untag as untag,
        upload as upload,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('api', 'attach_agent_instance', 'attach_agent_template', 'connect', 'create', 'delete', 'detach_agent_instance', 'detach_agent_template', 'disk_usage', 'download', 'edit', 'exec', 'filetree', 'frontend', 'get', 'list', 'memory_usage', 'tag', 'templates', 'terminal', 'transfer', 'untag', 'upload', ))
