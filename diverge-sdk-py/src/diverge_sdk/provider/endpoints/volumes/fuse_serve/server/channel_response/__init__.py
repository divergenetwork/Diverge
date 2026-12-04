"""What the provider answers on a FUSE serve's channels: one module per
ask, each the frame a caller's own server answers a mount's ask with,
and the filetree stream."""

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
