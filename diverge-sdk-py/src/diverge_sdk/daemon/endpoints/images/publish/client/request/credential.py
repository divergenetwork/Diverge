"""What a publish writes to the registry as."""

from __future__ import annotations

from diverge_sdk._model import Model

__all__ = ["Credential"]


class Credential(Model):
    """The credential a publish presents to the registry: a username and a
    password. The rules:

    1. **Two values, as a registry takes them.** The password is whatever
       the registry accepts beside the username — a password, an access
       token, a robot's secret.
    2. **For this publish alone.** The daemon hands it to the provider the
       publish is done on, which presents it to the registry and keeps
       nothing of it after. The daemon keeps it nowhere: its record of the
       request has the password replaced.
    3. **Never shown.** `Debug` prints the username and no password."""

    username: str
    """The username."""
    password: str
    """The password, or the token the registry takes in its place."""
