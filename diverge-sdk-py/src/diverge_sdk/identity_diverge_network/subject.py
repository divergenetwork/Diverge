"""A subject of `identity.diverge.network`, read."""

from __future__ import annotations

from .error import AccountError

__all__ = ["parts"]


def parts(subject: str) -> tuple[str, str]:
    """The username of the account that owns `subject` at
    `identity.diverge.network`, and the subject's name:
    `<username>.<name>`, read. The rules:

    1. **Split at the first period**, and no other. A username holds
       none, and the name is everything after it.
    2. **Neither is empty.**

    What a username and a name may otherwise be is
    `identity.diverge.network`'s to say. A subject that is not so is
    `subject`: no subject of `identity.diverge.network`'s.
    """
    username, dot, name = subject.partition(".")
    if dot and username and name:
        return username, name
    raise AccountError("subject", subject=subject)
