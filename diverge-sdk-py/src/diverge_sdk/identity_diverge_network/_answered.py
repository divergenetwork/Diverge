"""A token endpoint's answer."""

from __future__ import annotations

from pydantic import ConfigDict, Field

from diverge_sdk._model import Model

__all__: list[str] = []


class Answered(Model):
    """A token endpoint's answer, RFC 6749 §5.1. Its repr shows no
    token."""

    model_config = ConfigDict(strict=True)

    access_token: str | None = Field(default=None, repr=False)
    """The access token."""
    expires_in: int | None = Field(default=None, ge=0, le=(1 << 64) - 1)
    """The seconds it is good for, where it expires."""
    refresh_token: str | None = Field(default=None, repr=False)
    """A refresh token."""
    id_token: str | None = Field(default=None, repr=False)
    """The ID token."""
