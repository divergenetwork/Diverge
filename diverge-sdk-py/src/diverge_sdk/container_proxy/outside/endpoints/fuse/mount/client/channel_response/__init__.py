"""What the server sends back on a mount, one module per kind of ask the
proxy opens.

Each is the caller's answer, relayed: what the file or directory holds,
what an entry is, whether a change took; the shape
`shared.containers.fuse` defines."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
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
    __getattr__, __dir__ = submodules(__name__, ("list", "mkdir", "read", "remove", "rename", "setattr", "stat", "truncate", "write"))
