"""Whether a path is one of names."""

from __future__ import annotations

from collections.abc import Sequence

__all__ = ["ok"]


def ok(path: Sequence[str]) -> bool:
    """Whether every component of `path` is a name: not empty, not `.`
    or `..`, and holding no `/` and no NUL. The rule every path in this
    protocol answers to, a mount's included: a provider descends names
    and never resolves a path, so a component that is not a name is not
    an instruction it could follow, and is refused before anything is
    looked at. An empty path passes (it is the root) and whether the
    root is allowed is the endpoint's to say."""
    return all(name not in ("", ".", "..") and "/" not in name and "\0" not in name for name in path)
