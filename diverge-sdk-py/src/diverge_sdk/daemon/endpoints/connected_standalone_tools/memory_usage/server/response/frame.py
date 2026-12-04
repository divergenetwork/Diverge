"""What a server's response frame carries for a connected standalone
tool's memory usage."""

from __future__ import annotations

from diverge_sdk.daemon import usage
from diverge_sdk.daemon.usage import decode, encode

__all__ = ["Frame", "encode", "decode"]

Frame = usage.Frame
"""The answer: the one every usage has. See `usage.Frame`."""
