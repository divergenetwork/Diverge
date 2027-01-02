"""One exposure, as a get and a list answer it."""

from __future__ import annotations

from diverge_sdk._model import Model

from .door import Door

__all__ = ["Exposure"]


class Exposure(Model):
    """Where one `Expose` of a tool is reached: the door, the path it has,
    and its URL. A tool's exposures are its template's, in order, for as
    long as something has the tool."""

    door: Door
    """Which door."""
    path: str
    """The last part of its URL: the entry's own, or the one the civilization
    derived."""
    url: str
    """The whole URL: the address the public reaches the civilization at, a
    `/`, and the path."""
