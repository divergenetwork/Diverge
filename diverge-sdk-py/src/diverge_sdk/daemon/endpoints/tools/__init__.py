"""Dependency tools: one per dependency template and owner, as far as
its image's scope shares it, with the agents that depend on it and the
tool running from it.

A dependency template is a `shared.containers.dependencies.Template` an
agent's program declares at its registration, held by its id, the hash
of its canonical bytes. A DEPENDENCY TOOL is that template under one
OWNER, which the image's scope decides: `instance`, one tool per agent
instance, owned by that agent; `template`, one tool, owned by nobody.
Nothing on this wire makes one: the first registration that declares
the template under that owner does, and every registration RESETS what
the agent depends on. No request here deletes a tool: an instance tool
goes with its agent's delete, and a template's every tool with the
delete of the dependency template's postgres compartment, or, where none
was ever opened, as soon as no agent is attached.

`get` answers one tool by its template and its owner, as a list would;
`list` lists them, narrowed, each with the agents that depend on it and
the one run from it, if its container is up; `tag` and `untag` change
one tool's tags.

A tool has at most one run, deployed when an agent that declares it
starts. A tool is named by a `reference.Dependency`, its template and
its owner, for `filetree`, `download`, `upload` and `transfer`, which
deploy one not running and hold it up while they run; `exec` and
`terminal` run in it; `frontend` and `api` send it one HTTP request.
`memory_usage` and `disk_usage` ask how much one's container is using
now: see `daemon.usage`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        api as api,
        disk_usage as disk_usage,
        download as download,
        exec as exec,
        filetree as filetree,
        frontend as frontend,
        get as get,
        list as list,
        memory_usage as memory_usage,
        tag as tag,
        terminal as terminal,
        transfer as transfer,
        untag as untag,
        upload as upload,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('api', 'disk_usage', 'download', 'exec', 'filetree', 'frontend', 'get', 'list', 'memory_usage', 'tag', 'terminal', 'transfer', 'untag', 'upload', ))
