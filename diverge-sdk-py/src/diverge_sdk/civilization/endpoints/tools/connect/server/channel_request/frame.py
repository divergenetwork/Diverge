"""What a server's channel request frame carries on a connect."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Model, Strict, is_none
from diverge_sdk.civilization.endpoints.agents.message.client.request import message as request
from diverge_sdk.shared.containers._content import ContentBlocks
from diverge_sdk.shared.containers.structured_decisions.question import Question
from diverge_sdk.shared.mcp.attestation.account_agent import AccountAgent
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = [
    "Frame",
    "FRAME",
    "MessageVariant",
    "MessageCancelVariant",
    "Message",
    "MESSAGE",
    "ChatMessage",
    "StructuredDecisionsMessage",
    "of",
    "MessageCancel",
    "encode",
    "decode",
]


class ChatMessage(Model):
    """A `Message` whose `request.Message` is a chat message: the `id`
    and the agent, then the message's `type` and members, flattened,
    then `watch`."""

    id: str
    """The message, among everything this connect carries: rule 4 of
    `Message`."""
    agent: AccountAgent
    """Whom it is for: rule 2 of `Message`."""
    type: Literal["chat"] = "chat"
    content: ContentBlocks
    """The message's content, in order."""
    watch: bool | None = Field(default=None, exclude_if=is_none)
    """Whether to watch, as a message request's `watch` says."""

    @property
    def message(self) -> request.Chat:
        """What is asked, as the `request.Message` it is."""
        return request.Chat(content=self.content)


class StructuredDecisionsMessage(Model):
    """A `Message` whose `request.Message` is a structured decision: the
    `id` and the agent, then the message's `type` and members,
    flattened, then `watch`."""

    id: str
    """The message, among everything this connect carries: rule 4 of
    `Message`."""
    agent: AccountAgent
    """Whom it is for: rule 2 of `Message`."""
    type: Literal["structured_decisions"] = "structured_decisions"
    content: ContentBlocks
    """The prompt's content, in order."""
    questions: list[Question]
    """The questions, in order: see `Question`."""
    watch: bool | None = Field(default=None, exclude_if=is_none)
    """Whether to watch, as a message request's `watch` says."""

    @property
    def message(self) -> request.StructuredDecisions:
        """What is asked, as the `request.Message` it is."""
        return request.StructuredDecisions(content=self.content, questions=self.questions)


Message = Annotated[ChatMessage | StructuredDecisionsMessage, Field(discriminator="type")]
"""One thing a tool asks the agent a connect is held for: an
`agents.message` request (`civilization.endpoints.agents.message`), put by
the tool's own container to the civilization that runs it and carried here,
with whom it is for said the way the connect said it. Its members are
the `id`, the `agent`, what is asked (the `type` and that kind's
members of the request's `Message`, flattened in) and `watch`. The
rules:

1. **Served as a message request is.** The civilization that holds the
   connect checks the content against the agent's image, gives the
   message its place in the agent's order as it reads it, admits it,
   and answers on this channel exactly what it would answer the request
   on a scope: its fate, or, watched, what the agent's log took of it.
   See `civilization.endpoints.agents.message.server.response.Frame`.
2. **For the connect's own agent.** `agent` is the agent the connect
   was opened for. A request naming any other is answered
   `not_connected` and reaches nobody.
3. **No grant is judged.** The connect held for the agent is what
   allows the tool to ask it.
4. **Its `id` is the asking civilization's**, minted for this one message,
   and is what a `MessageCancel` names. A channel's number is each
   hop's own where the connect is relayed, so it names nothing end to
   end."""

MESSAGE: TypeAdapter[ChatMessage | StructuredDecisionsMessage] = TypeAdapter(Message)


def of(
    id: str,  # noqa: A002 - the Rust's member
    agent: AccountAgent,
    message: request.Message,
    watch: bool | None = None,
) -> ChatMessage | StructuredDecisionsMessage:
    """The `Message` that asks `agent` `message` under `id`: the Rust's
    struct, built from its members."""
    if isinstance(message, request.Chat):
        return ChatMessage(id=id, agent=agent, content=message.content, watch=watch)
    return StructuredDecisionsMessage(
        id=id, agent=agent, content=message.content, questions=message.questions, watch=watch
    )


class MessageCancel(Model):
    """The tool wants no more of what a watched message answers: its own
    request was cancelled, or its container is gone. The rules:

    1. **Of the watch, never of the message.** Nothing takes a message
       back: it goes to the agent, or has, as though unwatched.
    2. **By the message's `id`.** The civilization that holds the connect
       stops watching for that message and finishes its channel; what it
       had already answered precedes the finish.
    3. **Nothing for what is over.** An `id` that names no message still
       being answered changes nothing.
    4. **Not the wire's cancel.** The wire's own cancels go from a
       client to its server (see `wire.cancel`) and this goes the other
       way, so it is a request of this endpoint's own: it needs room as
       any channel request does, and is acted on by whoever serves the
       connect's asks."""

    id: str
    """The message: its `id`, as its `Message` carried it."""


class MessageVariant(Strict):
    """The tool asks the agent something. Tag `0`."""

    message: Message


class MessageCancelVariant(Strict):
    """The tool wants no more of a message's watch. Tag `1`."""

    message_cancel: MessageCancel


Frame = MessageVariant | MessageCancelVariant
"""What the civilization that runs a tool asks, over a connect held for an
agent, of the civilization that holds it.

A payload leads with one byte saying which, and JSON follows it.

| tag | asks | answered by |
|-----|------|-------------|
| `0` | `MessageVariant` | what an `agents.message` answers, frame for frame, then the finish |
| `1` | `MessageCancelVariant` | a bare finish |"""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

_MESSAGE = 0
"""Tag for `MessageVariant`."""

_MESSAGE_CANCEL = 1
"""Tag for `MessageCancelVariant`."""


def encode(frame: Frame) -> bytes:
    """A tag, then that variant's own JSON."""
    if isinstance(frame, MessageVariant):
        return tagged(_MESSAGE, json(frame.message, MESSAGE))
    return tagged(_MESSAGE_CANCEL, json(frame.message_cancel))


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised. A tag that is neither of this
    frame's two is the `unexpected_tag` error."""
    tag, rest = split_tag(data)
    if tag == _MESSAGE:
        return MessageVariant(message=parse(MESSAGE, rest))
    if tag == _MESSAGE_CANCEL:
        return MessageCancelVariant(message_cancel=parse(MessageCancel, rest))
    raise DecodeError("unexpected_tag", tag)
