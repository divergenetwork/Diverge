"""Attach request data.

What a caller hands the daemon to attach a tool to every agent of a
template: the tool's name and the template's id, and nothing else."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
