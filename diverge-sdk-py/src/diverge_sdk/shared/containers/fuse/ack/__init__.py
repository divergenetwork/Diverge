"""The answer to an ask that either happened or did not: ok, the
refusal a read-only volume gives every change, or the error. What
`write`, `truncate`, `setattr`, `remove`, `rename` and `mkdir` are
answered with; `Refused` is the owned form a caller answers a mutation
with, before it is a frame.
"""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .refused import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
