"""Asking for a device code."""

from __future__ import annotations

from pydantic import ConfigDict, Field

from diverge_sdk import file_lock
from diverge_sdk._model import Model

from .. import key as _key
from .._claims import now, saturating
from .._discovery import at, discover
from .._oauth import post
from .._proof import ALG
from ..error import IdentityError
from ..identities import Identities, folder_owned
from ..name import Name
from .pending import Pending

__all__: list[str] = []

_INTERVAL = 5
"""The interval RFC 8628 §3.2 has a client poll at when the issuer
names none."""

_U64 = (1 << 64) - 1


def scoped(scope: str) -> str:
    """`scope` with `openid` and `offline_access` added where it lacks
    them: the ID token names the subject, and `offline_access` is how
    most issuers are asked for a refresh token. Split at ASCII
    whitespace, as the Rust splits it."""
    values = [value for value in scope.replace("\t", " ").replace("\n", " ").replace("\f", " ").replace("\r", " ").split(" ") if value]
    for needed in ("openid", "offline_access"):
        if needed not in values:
            values.append(needed)
    return " ".join(values)


class DeviceCode(Model):
    """The device authorization endpoint's answer, RFC 8628 §3.2. Its
    repr shows no device code."""

    model_config = ConfigDict(**Model.model_config, strict=True)

    device_code: str = Field(repr=False)
    user_code: str
    verification_uri: str
    verification_uri_complete: str | None = None
    expires_in: int = Field(ge=0, le=_U64)
    interval: int | None = Field(default=None, ge=0, le=_U64)


async def login(identities: Identities, name: Name, client_id: str, scope: str, resource: str | None) -> Pending:
    """`Identities.login`: the lock waited for."""
    paths = identities.paths(name)
    await folder_owned(paths.folder)
    try:
        held = await file_lock.wait_exclusive(paths.lock)
    except file_lock.LockError as error:
        raise IdentityError("lock", cause=error) from error
    return await _begin(identities, held, name, client_id, scope, resource)


async def try_login(identities: Identities, name: Name, client_id: str, scope: str, resource: str | None) -> Pending:
    """`Identities.try_login`: the lock taken only if nobody holds it."""
    paths = identities.paths(name)
    await folder_owned(paths.folder)
    try:
        held = await file_lock.try_exclusive(paths.lock)
    except file_lock.LockError as error:
        raise IdentityError("lock", cause=error) from error
    if held is None:
        raise IdentityError("held", name=name)
    return await _begin(identities, held, name, client_id, scope, resource)


async def _begin(identities: Identities, held: file_lock.Held, name: Name, client_id: str, scope: str, resource: str | None) -> Pending:
    """The login, the identity's lock in hand: the identity's key read,
    and made where it has none; the discovery document read, which must
    name `ES256` among the algorithms the issuer takes a proof signed
    with; the device code asked for; and the `Pending` holding the lock
    from here on -- a failure here lets it go at once."""
    try:
        issuer = name.issuer
        key = await _key.ensure(identities.paths(name))
        discovery = await discover(identities.http, issuer)
        # An issuer that takes no proof signed as this host signs one
        # binds no token to the identity's key, and is not signed in at.
        if ALG not in discovery.dpop_signing_alg_values_supported:
            raise IdentityError(
                "discovery",
                why=f"the document at `{at(issuer)}` names no `{ALG}` among its `dpop_signing_alg_values_supported`: the issuer binds no token to a key as RFC 9449 does",
            )
        device = discovery.device_authorization_endpoint
        if device is None:
            raise IdentityError("discovery", why=f"the document at `{at(issuer)}` names no device authorization endpoint")
        asked = scoped(scope)
        form = [("client_id", client_id), ("scope", asked)]
        if resource is not None:
            form.append(("resource", resource))
        answer = await post(identities.http, device, form, None, DeviceCode)
        code = answer.answered
        if code is None:
            refusal = answer.refused
            assert refusal is not None
            raise IdentityError("refused", code=refusal.error, description=refusal.error_description)
        return Pending(
            user_code=code.user_code,
            verification_uri=code.verification_uri,
            verification_uri_complete=code.verification_uri_complete,
            expires_in=code.expires_in,
            identities=identities,
            name=name,
            held=held,
            issuer=discovery.issuer,
            client_id=client_id,
            token_endpoint=discovery.token_endpoint,
            scope=asked,
            resource=resource,
            key=key,
            device_code=code.device_code,
            interval=code.interval if code.interval is not None else _INTERVAL,
            expires=saturating(now() + code.expires_in),
        )
    except BaseException:
        held.release()
        raise
