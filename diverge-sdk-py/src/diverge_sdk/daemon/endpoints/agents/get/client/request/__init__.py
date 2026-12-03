"""Get request data: which agent, and nothing else."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
