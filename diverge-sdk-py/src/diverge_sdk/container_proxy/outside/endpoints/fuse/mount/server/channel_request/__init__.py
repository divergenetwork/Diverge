"""The channels the proxy opens on the server during a mount: the mount's
nine asks. See `Frame`.

What each carries is defined here, beside the frame, because it rides
no other wire with the mount left off: the provider's channel toward
the caller carries the same asks with the mount's id in front, and here
the scope is the mount, as it is the volume on a `volumes.fuse_serve`
scope, which carries these very frames. `Path` is the whole ask where
nothing but the path is carried; `Read`, `Write` and `Rename` prefix the
path because something follows it; `Truncate` and `Setattr` put their
fixed bytes before it. Each has its own `encode` and `decode`, as the
Rust's do; the prefix is `shared.containers.fuse.prefixed`'s.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .path import *  # noqa: F403
from .read import *  # noqa: F403
from .rename import *  # noqa: F403
from .setattr import *  # noqa: F403
from .truncate import *  # noqa: F403
from .write import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
