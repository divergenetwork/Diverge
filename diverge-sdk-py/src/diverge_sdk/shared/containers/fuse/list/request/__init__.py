""" the mount and the directory's path, answered with one message (its
entries, or that there is no such directory) then the close.:The ask:
the mount, and the directory's path in it, a `Target`, empty for the
root."""

from ...target import Target, decode_target, encode_target

__all__ = ["Request", "encode", "decode"]

Request = Target
"""The ask: a `Target`."""

encode = encode_target
"""The id behind its length, then the path."""

decode = decode_target
"""A request out of its bytes."""
