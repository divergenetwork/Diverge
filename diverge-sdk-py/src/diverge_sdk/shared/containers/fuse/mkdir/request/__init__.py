""" the mount and the new directory's path, answered with one message
(ok, or error) then the close.:The ask: the mount, and the new
directory's path in it, a `Target`, never empty, its parent an
existing directory."""

from ...target import Target, decode_target, encode_target

__all__ = ["Request", "encode", "decode"]

Request = Target
"""The ask: a `Target`."""

encode = encode_target
"""The id behind its length, then the path."""

decode = decode_target
"""A request out of its bytes."""
