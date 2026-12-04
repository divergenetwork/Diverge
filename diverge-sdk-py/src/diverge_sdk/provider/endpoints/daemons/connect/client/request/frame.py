"""What a client's request frame carries for a connect."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.shared.identity import Identity
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Connect to the daemon accepting under `daemon`, through the
    provider. The tag, then this as JSON: `{"daemon":{"issuer":...,
    "subject":...}}`."""

    daemon: Identity
    """The acceptor, by the identity the provider knows it by: what its
    accept scope was answered with."""


TAG = 25
"""This frame's tag among the scope-opening requests. See the table in
`provider.endpoints` for the whole allocation."""


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as JSON."""
    return tagged(TAG, json(frame))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: the tag checked, then the JSON."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return parse(Frame, rest)
