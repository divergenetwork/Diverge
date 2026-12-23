"""One identity, as a list answers it."""

from __future__ import annotations

from diverge_sdk._model import Model

__all__ = ["Identity"]


class Identity(Model):
    """One identity signed in on the civilization's host: its issuer, its
    subject, and the tags the civilization keeps on it. No token is ever
    answered."""

    issuer: str
    """The issuer, exactly as its tokens' `iss` names it."""
    subject: str
    """The subject: its tokens' `sub`."""
    tags: list[str]
    """The tags on it, as `tag` put them, sorted; none where it has
    none."""
