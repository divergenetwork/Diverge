"""The login response: the code to approve, then the outcome, or a
refusal."""


from diverge_sdk._lazy import submodules

from .pending import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
