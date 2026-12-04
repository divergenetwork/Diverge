"""What the proxy sends back on a FUSE serve, one module per kind of
channel the server opens.

Each ask's is the shared vocabulary's own answer (what the file or the
directory holds, what an entry is, whether a change took) the shape
`shared.containers.fuse` defines, answered from the container's
filesystem. `filetree` is the one stream: the subtree, then every change
in it."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        filetree as filetree,
        list as list,
        mkdir as mkdir,
        read as read,
        remove as remove,
        rename as rename,
        setattr as setattr,
        stat as stat,
        truncate as truncate,
        write as write,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("filetree", "list", "mkdir", "read", "remove", "rename", "setattr", "stat", "truncate", "write"))
