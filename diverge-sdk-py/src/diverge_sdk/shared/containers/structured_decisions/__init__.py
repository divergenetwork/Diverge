"""A structured decision: a prompt and typed questions, answered with
numbers.

Beside chat, the other thing an agent may be asked. A `Decision` is
content, as a chat message's is, and one or more `Question`s, each of
one of three kinds: a choice among options, a score along levels, or a
noul, a single number. The agent's program answers every question at
once with an `Answer` apiece, under the question's id.

The two share one order toward the agent and run apart. A chat message
joins a loop that is running; a decision waits for the agent's program
to be idle, starts a run of its own, and is waited for to that run's
end before anything else (chat or decision) is handed over. The
container proxy keeps that order, by the `index` every enqueue of
either kind carries: see `enqueue`.

`validate` is what a caller's questions are held to before they are
sent on, and `info.StructuredDecisions.lacking` what their content is
held to.

`Noul`, `Choice` and `Score` are the answers' shapes, as the Rust names
them; the question kinds are `NoulVariant`, `ChoiceVariant` and
`ScoreVariant`.
"""

from diverge_sdk._lazy import submodules

from .answer import *  # noqa: F403
from .choice_option import *  # noqa: F403
from .decision import *  # noqa: F403
from .question import *  # noqa: F403
from .validate import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
