"""A provider-held terminal's answers (its id, its output, and done)
and a frontend request's, which is an API request's too."""

from __future__ import annotations

from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.containers.frontend import output as frontend
from diverge_sdk.shared.containers.terminal import output, session

from .answered import Answered, Item, Refusal

__all__ = ["TerminalOpened", "TerminalDone", "TerminalOutput", "FrontendOutput", "ApiOutput"]


def TerminalOpened(payload: bytes) -> Item[int] | Refusal[shared_error.Error]:
    """`terminal_open`'s answer: the id."""
    answer = session.decode_opened(payload)
    if isinstance(answer, session.OpenedVariant):
        return Item(answer.opened)
    return Refusal(answer.error)


def TerminalDone(payload: bytes) -> Item[None] | Refusal[shared_error.Error]:
    """`terminal_stdin`'s, `terminal_resize`'s and `terminal_close`'s
    answer: done."""
    answer = session.decode_answer(payload)
    if isinstance(answer, session.ErrorVariant):
        return Refusal(answer.error)
    return Item(None)


def TerminalOutput(payload: bytes) -> Item[output.Owned] | Refusal[shared_error.Error]:
    """`terminal_attach`'s stream: every frame of the terminal's output an
    item, its error among them."""
    return Item(output.decode(payload))


def FrontendOutput(payload: bytes) -> Item[frontend.Owned] | Refusal[shared_error.Error]:
    """A frontend request's stream: every frame of its answer an item, its
    error among them."""
    return Item(frontend.decode(payload))


ApiOutput: Answered[frontend.Owned, shared_error.Error] = FrontendOutput
"""An API request's stream (`shared.containers.api`): a frontend
request's, since the two answer in one form."""
