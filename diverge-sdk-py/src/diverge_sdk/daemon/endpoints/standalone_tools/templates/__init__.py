"""Tool templates: what a tool is made from, held by its hash.

The shape and the id are the daemon's one `daemon.template`, typed
`"tool"` here: everything about a tool that is not its name, not the
provider it runs on, not its own mounts, and not what its image says of
itself (the `shared.containers.info.Mode` its tools are kept by: lazy,
run while anything holds one, or eager, held as well by any agent
attached). The image is a tool's: its document's `type` is `tool`. A
caller makes one with `create` and names it afterwards by its id, so the
same template made twice is one template; a tool is created from a
template by that id, with a name, a provider and mounts of its own;
`get` answers one by id; `list` lists them, narrowed; `delete` removes
one no tool was made from; `tag` and `untag` change a template's tags,
which are the caller's and not in the template's hash. An agent template
and a tool template are two namespaces: each family lists and deletes
its own, and the `type` keeps their ids apart."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .tool_type import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        create as create,
        delete as delete,
        get as get,
        list as list,
        tag as tag,
        untag as untag,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('create', 'delete', 'get', 'list', 'tag', 'untag', ))
