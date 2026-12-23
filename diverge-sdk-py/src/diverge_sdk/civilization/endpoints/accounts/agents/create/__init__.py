"""Making an agent an account holds.

One request, one answer. A client names the agent by its four members,
and the account where it is not the client's own; the civilization makes the
record, its lease seven days from now, and answers when the lease ends.
One the account holds already is renewed and answered as existing, not
refused. The civilization answers forbidden, that no account is the one named,
or that it failed, and the scope finishes.

Split by who SENDS, as everywhere else. A client asks, so the question
is in `client`, and the civilization answers, so the answer is in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('client', 'server', ))
