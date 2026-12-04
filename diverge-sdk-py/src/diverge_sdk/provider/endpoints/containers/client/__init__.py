"""What the two container runs' executors share, and what the provider's
server borrows of it to speak the proxy's wire.

The family-agnostic part (`Answered` and its readers, and the error
types) is what the executors under `container_proxy.outside` use as the
caller's do: the provider's server is the client on that wire. The asks,
the answerers' dispatch, the family encoders, the running scope and its
pending writes are the caller's alone.

Every server-opened ask's request and answer is a `shared` type, and
every client-opened channel's answer is either shared or one of two
byte-identical envelopes, so the machinery that reads and answers them is
written once here and each scope's `execute` wraps it:

- `Ask`, the twenty-two asks a run scope's provider makes, owned, and the
  answer to each through the caller's `provider.client.Answerers` on a
  task of its own, read off the scope by one serving loop (`answer` and
  `serve`, not part of the surface).
- `Answered`, what one client-opened channel's frames decode to, and the
  two readers over it: `ChannelStream` for a channel that streams,
  `unary` for one that answers once.
- `Scoped`, the running scope every `ExecuteHandle` wraps: its handle and
  number, its pending `Writes`, and the main stream's end, which every
  handle's `wait` reports.
- `Encoders`, the frames a family encodes for the shared machinery, since
  each family's channel frames are its own type."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .answered.answered import Answered as Answered
from .ask import *  # noqa: F403
from .encoders import *  # noqa: F403
from .open_error import *  # noqa: F403
from .scoped import *  # noqa: F403
from .streams import *  # noqa: F403
from .unary import *  # noqa: F403
from .writes import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        answered as answered,
        streams as streams,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("answered", "streams"))
