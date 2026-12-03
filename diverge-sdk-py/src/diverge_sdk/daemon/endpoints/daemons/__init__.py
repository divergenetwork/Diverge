"""A daemon's records of other daemons."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .id import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
