"""Upload request data.

`Frame` says which volume, where, and for a directory which files. The
bytes themselves do not travel here: the daemon asks for them."""

from .frame import *  # noqa: F403
