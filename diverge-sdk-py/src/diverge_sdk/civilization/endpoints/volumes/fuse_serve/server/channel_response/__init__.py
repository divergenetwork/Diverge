"""What the civilization sends back on the channels a caller opens on its FUSE
serve scope: the provider's serve's own answers, one module per kind,
as the provider answered them. The cancel is answered with a bare
finish.

Re-exported whole rather than aliased one by one: there are ten kinds,
each the provider's, and the path says where this scope's answers are
found. Each is the provider's own module, loaded when first named."""

import builtins
import importlib
from types import ModuleType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from diverge_sdk.provider.endpoints.volumes.fuse_serve.server.channel_response import (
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

_SOURCE = "diverge_sdk.provider.endpoints.volumes.fuse_serve.server.channel_response"
_KINDS = ("filetree", "list", "mkdir", "read", "remove", "rename", "setattr", "stat", "truncate", "write")


def __getattr__(name: str) -> ModuleType:
    if name in _KINDS:
        module = importlib.import_module(f"{_SOURCE}.{name}")
        globals()[name] = module
        return module
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> "builtins.list[str]":
    return sorted(set(globals()) | set(_KINDS))
