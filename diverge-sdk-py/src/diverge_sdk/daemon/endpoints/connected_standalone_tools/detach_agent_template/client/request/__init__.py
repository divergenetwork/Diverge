"""Detach request data.

What a caller hands the daemon to detach a connected tool from every
agent of a template: the tool and the template's id, and nothing else."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
