"""Performing a read scope, rather than describing it.

`execute` opens the scope of one image, reads whether the provider holds
it, and where it does hands back an `ExecuteHandle`: one method per ask
(`manifest`, `blob`, `prove`, `info`, the three icons) each its own
channel, and `cancel` to end the scope. The readers are the run's: the
same shared frames answer the same three asks there, and `answered`
reads them once for both."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .error import *  # noqa: F403
from .execute import *  # noqa: F403
from .execute_handle import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        answered as answered,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("answered",))
