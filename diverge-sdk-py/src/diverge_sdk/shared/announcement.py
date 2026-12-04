"""Whether a daemon announces itself on a provider, and with what."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field, StrictBool, TypeAdapter

from .description import Description

__all__ = ["Announcement", "ANNOUNCEMENT", "announce"]

Announcement = Annotated[StrictBool | Description, Field(union_mode="left_to_right")]
"""What a provider's record says of the daemon announcing itself on
it: that it does not, that it does, or that it does with a text.
Untagged on the wire: a boolean, or a string.

| written | means |
|---------|-------|
| `false` | the daemon does not announce itself on the provider |
| `true` | it announces itself, with no text |
| `"..."` | it announces itself with this text |

The rules:

1. **Announced is listed.** A daemon that announces itself on a
   provider is in that provider's `daemons::list` for as long as it is
   connected, and is what another daemon finds it by. One that does
   not is found by nobody there.
2. **The text is a `Description`.** One line of plain text, 1 to 132
   characters, trimmed. A string that is none (the empty string among
   them) is no announcement, and does not validate: an announcement
   with no text is `true`, never `""`.
3. **Nothing else.** `null` and a number are no announcement."""

ANNOUNCEMENT: TypeAdapter[bool | str] = TypeAdapter(Announcement)


def announce(announcement: bool | str) -> tuple[bool, str | None]:
    """What the daemon holds open on the provider: `(False, None)`, no
    announce; `(True, None)`, an announce with no text; `(True, text)`,
    an announce with the text."""
    if isinstance(announcement, bool):
        return announcement, None
    return True, announcement
