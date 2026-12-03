"""A request to an issuer's token or device endpoint, and its answer."""

from __future__ import annotations

from typing import Generic, TypeVar

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from diverge_sdk._model import Model

from ._proof import HEADER, NONCE, proof
from .error import IdentityError
from .key import Key

__all__: list[str] = []

T = TypeVar("T", bound=BaseModel)


class Tokens(Model):
    """A token endpoint's answer, RFC 6749 §5.1. Its repr shows no
    token."""

    model_config = ConfigDict(**Model.model_config, strict=True)

    access_token: str = Field(repr=False)
    """The access token."""
    expires_in: int | None = Field(default=None, ge=0, le=(1 << 64) - 1)
    """The seconds it is good for."""
    refresh_token: str | None = Field(default=None, repr=False)
    """A refresh token, new or rotated."""
    id_token: str | None = Field(default=None, repr=False)
    """The ID token."""
    scope: str | None = None
    """The scope granted, where it differs from the one asked."""


class Refusal(Model):
    """An endpoint's refusal, RFC 6749 §5.2."""

    model_config = ConfigDict(**Model.model_config, strict=True)

    error: str
    """The error code."""
    error_description: str | None = None
    """What the issuer says went wrong."""


class Answer(Generic[T]):
    """What an endpoint answered: `answered`, with a success status, or
    `refused`, with another -- one of the two."""

    __slots__ = ("answered", "refused")

    def __init__(self, answered: T | None, refused: Refusal | None) -> None:
        self.answered = answered
        self.refused = refused


USE_NONCE = "use_dpop_nonce"
"""The refusal an issuer answers a proof that lacks the nonce it wants,
RFC 9449 §8."""


async def post(http: httpx.AsyncClient, url: str, form: list[tuple[str, str]], key: Key | None, kind: type[T]) -> Answer[T]:
    """POST `form` to `url`, form-encoded, and read the answer: a
    success status as `kind`, any other as a `Refusal`. A body that is
    neither is `answer`, with the status and the body. No redirect is
    followed. The rules:

    1. **With a key, a proof.** Where `key` is given the
       request carries a `DPoP` header: a proof for this request, signed
       with the key. A request to the device authorization endpoint
       proves nothing, and is given no key.
    2. **A nonce asked for is given, once.** An issuer that refuses the
       request as `use_dpop_nonce` and names a nonce in its `DPoP-Nonce`
       header is asked again, once, with a new proof carrying that
       nonce. Its second answer is the answer, whatever it is.
    """
    nonce: str | None = None
    while True:
        headers: dict[str, str] = {}
        # Rule 1.
        if key is not None:
            headers[HEADER] = proof(key, url, nonce)
        try:
            response = await http.post(url, data=dict(form), headers=headers, follow_redirects=False)
        except httpx.HTTPError as error:
            raise IdentityError("http", cause=error) from error
        status = response.status_code
        wanted = response.headers.get(NONCE)
        body = response.content

        def unread() -> IdentityError:
            return IdentityError("answer", url=url, status=status, body=body.decode("utf-8", "replace"))

        if 200 <= status < 300:
            try:
                return Answer(kind.model_validate_json(body), None)
            except ValidationError:
                raise unread() from None
        try:
            refusal = Refusal.model_validate_json(body)
        except ValidationError:
            raise unread() from None
        # Rule 2.
        if key is not None and nonce is None and refusal.error == USE_NONCE and wanted is not None:
            nonce = wanted
            continue
        return Answer(None, refusal)
