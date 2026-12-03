"""The identity's file."""

from __future__ import annotations

from pydantic import ConfigDict, Field, ValidationError

from diverge_sdk._model import Model

from . import _files
from ._claims import I64_MAX, I64_MIN, claims, now, saturating
from ._oauth import Tokens
from .error import IdentityError
from .name import Name, Paths
from .token import Token

__all__: list[str] = []

_I64 = Field(ge=I64_MIN, le=I64_MAX)


class Record(Model):
    """Everything an identity's file holds: who it is, how it
    refreshes, and the tokens it holds now -- the Rust's `Record`,
    member for member and in its order, an absent value written `null`,
    its types held strictly as serde holds them. No type outside this
    module has it, and its repr shows no token."""

    model_config = ConfigDict(**Model.model_config, strict=True)

    issuer: str
    """The issuer identifier."""
    subject: str
    """The subject."""
    client_id: str
    """The client the identity signed in through."""
    token_endpoint: str
    """The issuer's token endpoint, from its discovery document at the
    login."""
    scope: str
    """The scope granted."""
    resource: str | None = None
    """The audience asked for at the login, asked again at every
    refresh."""
    refresh_token: str = Field(repr=False)
    """The refresh token: the newest the issuer answered."""
    access_token: str = Field(repr=False)
    """The access token."""
    access_expires: int = _I64
    """When the access token expires, in seconds since the Unix
    epoch."""
    id_token: str | None = Field(default=None, repr=False)
    """The ID token, where the issuer answered one."""
    id_expires: int | None = Field(default=None, ge=I64_MIN, le=I64_MAX)
    """When the ID token expires."""

    def name(self) -> Name:
        """The identity it is."""
        return Name(self.issuer, self.subject)

    def access(self) -> Token | None:
        """The access token, as handed out."""
        return Token(self.access_token, self.access_expires)

    def id(self) -> Token | None:
        """The ID token, as handed out, where there is one."""
        if self.id_token is None or self.id_expires is None:
            return None
        return Token(self.id_token, self.id_expires)

    def bound(self, thumbprint: bytes) -> bool:
        """Whether the access token held is bound to the key whose
        thumbprint is `thumbprint`, by its `cnf.jkt`: the one access
        token a handshake signed with that key can present. `False`
        where the access token is no JWT, or is bound to another key or
        to none."""
        read = claims(self.access_token)
        named = read.cnf.thumbprint() if read is not None and read.cnf is not None else None
        return named is not None and named == thumbprint

    @staticmethod
    def signed_in(issuer: str, client_id: str, token_endpoint: str, scope: str, resource: str | None, answer: Tokens) -> Record:
        """The record `answer` makes for a new sign-in: the issuer's
        answer to a login's token request. The subject is the ID token's
        `sub`, else `subject`; an answer with no refresh token is
        `no_refresh_token`, and one whose ID token has no `exp` --
        which OpenID Connect requires of one -- is `no_expiry`."""
        read = claims(answer.id_token) if answer.id_token is not None else None
        subject = read.sub if read is not None else None
        if subject is None:
            raise IdentityError("subject")
        if answer.refresh_token is None:
            raise IdentityError("no_refresh_token")
        record = Record(
            issuer=issuer,
            subject=subject,
            client_id=client_id,
            token_endpoint=token_endpoint,
            scope=scope,
            resource=resource,
            refresh_token=answer.refresh_token,
            access_token="",
            access_expires=0,
            id_token=None,
            id_expires=None,
        )
        record.take(answer)
        if record.id_expires is None:
            raise IdentityError("no_expiry")
        return record

    def take(self, answer: Tokens) -> None:
        """The tokens of `answer` taken in: the access token, and its
        expiry from `expires_in`, else from its own `exp`, else
        `no_expiry`; the refresh token where the answer rotated it; the
        scope where the answer has one; and the ID token where the
        answer has one -- and, where it has none, the ID token held let
        go: OpenID Connect lets a refresh answer none, and an ID token
        past its time is never presented, so the identity then holds
        none, which `no_id_token` says."""
        if answer.expires_in is not None:
            expires = saturating(now() + answer.expires_in)
        else:
            read = claims(answer.access_token)
            if read is None or read.exp is None:
                raise IdentityError("no_expiry")
            expires = read.exp
        self.access_token = answer.access_token
        self.access_expires = expires
        if answer.refresh_token is not None:
            self.refresh_token = answer.refresh_token
        if answer.id_token is not None:
            read = claims(answer.id_token)
            self.id_expires = read.exp if read is not None else None
            self.id_token = answer.id_token
        else:
            self.id_token = None
            self.id_expires = None
        if answer.scope is not None:
            self.scope = answer.scope


async def read(paths: Paths) -> Record | None:
    """The record at `paths`, or `None` when there is no such file.
    The caller holds the lock."""
    try:
        data = await _files.read(paths.record)
    except OSError as error:
        raise IdentityError("io", path=paths.record, cause=error) from error
    if data is None:
        return None
    try:
        return Record.model_validate_json(data)
    except ValidationError as error:
        raise IdentityError("json", path=paths.record, cause=error) from None


async def write(paths: Paths, record: Record) -> None:
    """Write `record` at `paths`: whole, to the staging file -- made
    owner-only -- and renamed over the record, as the Rust writes it:
    pretty-printed, its members in its order, an absent value `null`.
    The caller holds the lock, and the folder exists."""
    await _files.write_whole(paths.staging, paths.record, _files.pretty(record.model_dump()), lambda path, error: IdentityError("io", path=path, cause=error))
