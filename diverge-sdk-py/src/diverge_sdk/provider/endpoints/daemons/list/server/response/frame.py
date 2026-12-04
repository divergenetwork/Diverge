"""What a server's response frame carries for a daemons list."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared.identity import Identity
from diverge_sdk.shared.listing import change as listing
from diverge_sdk.wire.decode import DecodeError, split_tag

from diverge_sdk.provider.endpoints._postcard import Writer, decode as postcard_decode
from diverge_sdk.provider.endpoints.daemons._postcard import read_identity, write_identity
from .listed import Listed, read, write

__all__ = ["Frame", "FRAME", "Added", "Removed", "Listening", "NotListening", "encode", "decode", "change"]


class Added(Strict):
    """An announced identity, listed. Tag `0`, then the `Listed` as
    postcard. Nothing promises an order."""

    added: Listed


class Removed(Strict):
    """An identity listed already, as it was added, whose announce scope
    ended. Tag `1`, then the `Listed` as postcard."""

    removed: Listed


class Listening(Strict):
    """An identity listed already came to listen for messages (rule 8).
    Tag `3`, then the identity as postcard."""

    listening: Identity


class NotListening(Strict):
    """An identity listed already stopped listening for messages (rule
    8). Tag `4`, then the identity as postcard."""

    not_listening: Identity


Frame = Added | Removed | Literal["listed"] | Listening | NotListening | Literal["already_open", "unsupported"]
"""An announced connected identity and its announcement, as it comes to
be listed or goes; the word that the listing is whole; the word that one
listed came to listen for messages, or stopped; or a refusal. A payload
leads with one byte saying which (`0` added, `1` removed, `2` listed,
`3` listening, `4` not listening, `5` already open, `6` unsupported) and
the rest is that variant's own bytes. The rules:

1. **The snapshot.** First every identity connected to the provider that
   holds a `daemons.announce` open, each as `added`, the asking identity
   among them when it holds one itself.
2. **Listed, once.** Then exactly one `listed`, before any other
   response.
3. **Kept.** Then, for the scope's life, an identity whose announce
   scope opens as `added`, and one whose announce scope ends as
   `removed`, as it was added.
4. **Once per identity.** An identity is sent as added once while it is
   listed, and as removed only after it was added. Nothing is told as
   changed: an identity that changes its announcement cancels the scope
   and opens another, which is `removed`, then `added`.
5. **No end of its own.** The finish follows the caller's cancel or the
   caller's connection ending, and nothing else.
6. **The capability.** A provider that does not state `discovery` sends
   `unsupported` first and alone, and the finish follows it.
7. **One at a time.** A connection with a daemons list open already is
   sent `already_open` first and alone, and the finish follows it.
8. **Listening, by the key alone.** An identity listed already whose
   `daemons.listen` opens is sent `listening`, and one whose listen
   closes `not_listening`, each carrying the identity alone, and each
   only when it changes what was last told. `removed` carries the item
   with its `listening` as the events left it.

A scope that finishes with no response before it is an answer, not a
failure: the caller cancelled first, or the request was not served."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

ADDED = 0
REMOVED = 1
LISTED = 2
LISTENING = 3
NOT_LISTENING = 4
ALREADY_OPEN = 5
UNSUPPORTED = 6

_BARE: dict[str, int] = {"listed": LISTED, "already_open": ALREADY_OPEN, "unsupported": UNSUPPORTED}


def encode(frame: Frame) -> bytes:
    """The tag, then the `Listed` or the identity as postcard, or
    nothing."""
    if isinstance(frame, str):
        return bytes((_BARE[frame],))
    writer = Writer()
    if isinstance(frame, Added):
        write(writer.u8(ADDED), frame.added)
    elif isinstance(frame, Removed):
        write(writer.u8(REMOVED), frame.removed)
    elif isinstance(frame, Listening):
        write_identity(writer.u8(LISTENING), frame.listening)
    else:
        write_identity(writer.u8(NOT_LISTENING), frame.not_listening)
    return writer.finish()


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's postcard,
    read off the front, what follows it left unread."""
    tag, rest = split_tag(data)
    if tag == ADDED:
        return Added(added=postcard_decode(rest, read))
    if tag == REMOVED:
        return Removed(removed=postcard_decode(rest, read))
    if tag == LISTED:
        return "listed"
    if tag == LISTENING:
        return Listening(listening=postcard_decode(rest, read_identity))
    if tag == NOT_LISTENING:
        return NotListening(not_listening=postcard_decode(rest, read_identity))
    if tag == ALREADY_OPEN:
        return "already_open"
    if tag == UNSUPPORTED:
        return "unsupported"
    raise DecodeError("unexpected_tag", tag)


def change(frame: Frame) -> listing.Change[Listed] | None:
    """What this frame tells a listing, for `Listing.push`, or `None`
    where it tells a listing nothing a listing keeps by the item: a
    listening change, read by the key, or a refusal, which ends the
    scope. None is `Changed`."""
    if frame == "listed":
        return listing.Listed()
    if isinstance(frame, Added):
        return listing.Added(frame.added)
    if isinstance(frame, Removed):
        return listing.Removed(frame.removed)
    return None
