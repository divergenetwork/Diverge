"""How much a deployed container is using: the daemon's one answer to a
poll.

Eight requests ask it (`memory_usage` and `disk_usage` of an agent, a
standalone tool, a dependency tool and a connected standalone tool) and
each is answered with one `Frame`. The rules, the same for all eight:

1. **The container that runs now, and no other.** A thing with no
   container running is `not_deployed`: nothing is started for the
   question, and nothing is kept up for it.
2. **Not a use.** The question does not put off the end of a container
   that is idle.
3. **The provider's count, passed on.** The daemon keeps nothing of it:
   no last answer, no peak, no mean.
4. **A provider that does not count is not asked.** The daemon reads
   the provider's capabilities and says `unsupported` of a count they do
   not hold out. One whose capabilities hold the count out and which
   answers that it does not is an `error`, never `unsupported`.
5. **A connected standalone tool's container is another daemon's.** The
   daemon asks that daemon and passes back what it answers.
6. **The `usage` action** of the thing's kind of grant allows both
   questions."""

from diverge_sdk._lazy import submodules

from diverge_sdk.shared.containers.usage.response.usage import Usage as Usage

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
