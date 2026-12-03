"""Info request data: nothing but, optionally, the daemon to ask instead."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
