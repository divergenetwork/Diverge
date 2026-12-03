"""Why a document's text would not read."""

from __future__ import annotations

from typing import Literal

__all__ = ["ParseError", "ParseErrorKind"]

ParseErrorKind = Literal["no_frontmatter", "unterminated", "json", "type", "name", "not_object", "neither"]
"""Which rule of `parse` the text broke, in the order the rules are
checked:

- `no_frontmatter`: the text does not begin with a line that is exactly
  `---`.
- `unterminated`: no later line is exactly `---`, so the frontmatter
  never closes.
- `json`: the frontmatter is not JSON, is not an object, or is not an
  object of exactly its type's members: one is missing, one is none of
  its type's, or one is of the wrong type. The cause is the parser's.
- `type`: the frontmatter has no `type`, or its `type` is not the
  string `agent` or the string `tool`.
- `name`: the frontmatter's `name` is no image's name.
- `not_object`: the frontmatter's `schema` is not an object.
- `neither`: an agent's frontmatter in which neither `chat` nor
  `structured_decisions` is an object."""

_MESSAGES: dict[ParseErrorKind, str] = {
    "no_frontmatter": "document does not open with a `---` line",
    "unterminated": "document frontmatter is never closed by a `---` line",
    "json": "document frontmatter is not what its type's is",
    "type": "document frontmatter does not say its type, `agent` or `tool`",
    "name": "document name is no image's name: 1 to 128 bytes, of letters and digits joined by `.`, `_`, `__` or hyphens",
    "not_object": "document schema is not a JSON object",
    "neither": "an agent's document says neither how it chats nor how it makes structured decisions",
}


class ParseError(ValueError):
    """A `/.diverge/DIVERGE.md` that is not one: `kind` names the rule
    of `parse` the text broke. For `json`, the parser's error is the
    `__cause__`."""

    kind: ParseErrorKind
    """Which."""

    def __init__(self, kind: ParseErrorKind, detail: str | None = None) -> None:
        message = _MESSAGES[kind]
        super().__init__(message if detail is None else f"{message}: {detail}")
        self.kind = kind
