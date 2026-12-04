"""What a publish writes to the registry as."""

from __future__ import annotations

import json

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard

__all__ = ["Credential", "show", "write_credential", "read_credential"]


class Credential(Model):
    """The credential a publish presents to the registry: a username and
    a password.

    1. **Two values, as a registry takes them.** The password is whatever
       the registry accepts beside the username: a password, an access
       token, a robot's secret.
    2. **For this publish alone.** The provider presents it to the
       registry named and to that registry's token service, for the
       length of the publish, and keeps nothing of it after.
    3. **Never shown.** Its `repr` prints the username and no
       password."""

    username: str
    """The username."""
    password: str
    """The password, or the token the registry takes in its place."""

    def __repr__(self) -> str:
        return show(self)

    def __str__(self) -> str:
        return show(self)


def show(credential: Credential) -> str:
    """The username, and that there is a password: rule 3, as the Rust's
    `Debug`."""
    return f'Credential {{ username: {json.dumps(credential.username, ensure_ascii=False)}, password: "\u2026" }}'


def write_credential(writer: postcard.Writer, credential: Credential) -> None:
    """As postcard."""
    writer.string(credential.username).string(credential.password)


def read_credential(reader: postcard.Reader) -> Credential:
    """Read from postcard."""
    username = reader.string()
    return Credential(username=username, password=reader.string())
