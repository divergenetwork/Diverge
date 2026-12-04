"""Performing the exchange, rather than describing it.

`execute` opens an exposure and hands back an `Exposing`: the scope
held for as long as the path is exposed, yielding every request the
provider forwards on it as an `Incoming` (its head, and the means to
take its `Body` and to give its `Answer`)."""

from .execute import *  # noqa: F403
from .exposing import *  # noqa: F403
from .incoming import *  # noqa: F403

__all__ = [  # noqa: F405
    "ExecuteError",
    "Kinds",
    "execute",
    "End",
    "Exposing",
    "Answer",
    "Body",
    "Incoming",
    "Piece",
]
