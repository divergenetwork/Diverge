""" the mount and the path of a file or an empty directory, answered with
one message (ok, or error) then the close.:The ask: the mount, and the
entry's path in it, a `Target`, never empty: the root cannot be
removed."""

from diverge_sdk._lazy import submodules

from ...target import Target, decode_target, encode_target

__all__ = ["Request", "encode", "decode"]

Request = Target
"""The ask: a `Target`."""

encode = encode_target
"""The id behind its length, then the path."""

decode = decode_target
"""A request out of its bytes."""

__getattr__, __dir__ = submodules(__name__, ())
