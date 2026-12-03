"""The one message on the path: ok, or error: the `ack`."""

from diverge_sdk._lazy import submodules

from ...ack.frame import FRAME, ErrorVariant, Frame, decode, encode

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]

__getattr__, __dir__ = submodules(__name__, ())
