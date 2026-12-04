"""Why a handshake did not complete."""

from __future__ import annotations

from typing import Literal

__all__ = ["Error", "ErrorKind"]

ErrorKind = Literal["ended", "not_auth", "malformed", "key", "signature", "exchange", "present", "refused", "send"]
"""Which step: the connection gone before the other end's handshake
frame; its frame not an auth frame; its frame unreadable; the other
end's key not the one its token is bound to; its signature not its
key's over this handshake; a key exchange that yielded no shared
secret (the connector's encapsulation key is not one, or the X25519
shared secret is all zero); this end with no token to present; the other end's token not
accepted; or a frame that could not be sent."""

_SAID: dict[ErrorKind, str] = {
    "ended": "the connection ended before the other end's handshake frame",
    "not_auth": "the other end's frame was not a handshake frame",
    "malformed": "the other end's handshake frame could not be read",
    "key": "the other end's key is not the one its token is bound to",
    "signature": "the other end did not prove it holds the key its token names",
    "exchange": "the key exchange yielded no shared secret",
    "present": "this end has no token to present",
    "refused": "the other end's token is not accepted",
    "send": "the token could not be sent",
}


class Error(Exception):
    """What `connect` and `accept` fail with. None of it reaches the
    other end, which sees only the close: these are for the caller,
    which closes the connection, and its log. The reason an
    authenticator gave, or the payload's own error, is the cause."""

    kind: ErrorKind
    """Which step."""

    def __init__(self, kind: ErrorKind, why: str | None = None) -> None:
        super().__init__(_SAID[kind] if why is None else f"{_SAID[kind]}: {why}")
        self.kind = kind
