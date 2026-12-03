"""An issuer's discovery document."""

from __future__ import annotations

from urllib.parse import urlsplit

import httpx
from pydantic import ConfigDict, Field, ValidationError

from diverge_sdk._model import Model

from .error import IdentityError

__all__: list[str] = []

_LOOPBACK = frozenset(["127.0.0.1", "localhost", "::1"])
"""The hosts an `http` issuer may be at."""


class Discovery(Model):
    """What a login and a verification need of the document, OpenID
    Connect Discovery §3 and RFC 8628 §4."""

    model_config = ConfigDict(**Model.model_config, strict=True)

    issuer: str
    """The issuer identifier, which must be the one asked for."""
    token_endpoint: str
    """The token endpoint."""
    device_authorization_endpoint: str | None = None
    """The device authorization endpoint, where the issuer has one:
    what a device login needs."""
    jwks_uri: str | None = None
    """The key set's URL, where the issuer has one: what a verification
    needs."""
    dpop_signing_alg_values_supported: list[str] = Field(default_factory=list[str])
    """The algorithms the issuer takes a `DPoP` proof signed with, RFC
    9449 §5.1; absent for an issuer that takes none."""


async def discover(http: httpx.AsyncClient, issuer: str) -> Discovery:
    """The discovery document of `issuer`, at
    `<issuer>/.well-known/openid-configuration`. The rules:

    1. `issuer` is an absolute URL whose scheme is `https`, or `http`
       with a loopback host -- `127.0.0.1`, `localhost` or `[::1]` --
       else `issuer`.
    2. The document's `issuer` is `issuer`, exactly, else `discovery`:
       a document that names another issuer is not this one's.

    No redirect is followed. What the caller needs of it beyond that --
    a device authorization endpoint, a key set -- is the caller's to
    require.
    """
    try:
        url = urlsplit(issuer)
        host = url.hostname
    except ValueError:
        raise IdentityError("issuer", issuer=issuer) from None
    if not url.netloc or not (url.scheme == "https" or (url.scheme == "http" and host in _LOOPBACK)):
        raise IdentityError("issuer", issuer=issuer)
    try:
        response = await http.get(at(issuer), follow_redirects=False)
        if response.status_code >= 400:
            response.raise_for_status()
        document = Discovery.model_validate_json(response.content)
    except (httpx.HTTPError, ValidationError) as error:
        raise IdentityError("http", cause=error) from error
    if document.issuer != issuer:
        raise IdentityError("discovery", why=f"the document at `{at(issuer)}` names the issuer `{document.issuer}`")
    return document


def at(issuer: str) -> str:
    """Where `issuer`'s discovery document is."""
    return f"{issuer.rstrip('/')}/.well-known/openid-configuration"
