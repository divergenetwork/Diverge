"""What opens an API request: its method, its path and its headers, a
frontend request's own form, beneath another prefix."""

from __future__ import annotations

from diverge_sdk.shared.containers.frontend.request import Head, Request, beneath

__all__ = ["PREFIX", "Head", "Request", "reachable"]

PREFIX = "/api"
"""The prefix every reachable path begins with."""


def reachable(head: Head) -> bool:
    """Whether the path is one an API request may reach: one beneath
    `PREFIX`, by the frontend's own rules."""
    return beneath(head, PREFIX)


