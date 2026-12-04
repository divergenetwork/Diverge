"""The one message on the path: ok, or error: the `ack`."""

from ...ack.frame import FRAME, ErrorVariant, Frame, decode, encode

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]
