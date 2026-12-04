"""`identity.diverge.network`, asked as an account."""

from __future__ import annotations

import json
from typing import Any, TypeVar
from urllib.parse import urlsplit, urlunsplit

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from diverge_sdk._model import Model

from ._http import ask, json_of, success, text
from .error import AccountError
from .issuer import Issuer

__all__ = ["ISSUER_HEADER", "Subject", "RefreshToken", "approve", "username", "set_username", "username_taken"]

ISSUER_HEADER = "diverge-issuer"
"""The header that names the issuer the account's token is from."""

T = TypeVar("T", bound=BaseModel)

_I64 = (-(1 << 63), (1 << 63) - 1)


class Subject(Model):
    """One subject of an account's."""

    model_config = ConfigDict(strict=True)

    subject: str
    """The subject, whole: `<username>.<name>`, the `sub` of its
    tokens."""
    name: str
    """Its name: the second part."""
    refresh_tokens: int = Field(ge=0, le=(1 << 64) - 1)
    """How many refresh tokens it has that have not been ended."""


class RefreshToken(Model):
    """One of a subject's refresh tokens, described: where it was signed
    in and where it was last spent, and never the token."""

    model_config = ConfigDict(strict=True)

    id: str
    """The refresh token's id: no token, and what it is ended by."""
    created: int = Field(ge=_I64[0], le=_I64[1])
    """When the login that made it was approved, in seconds since the
    Unix epoch."""
    ip: str
    """The address the device asked for its code from."""
    user_agent: str | None = None
    """The `User-Agent` the device asked with, where it sent one."""
    last_used: int | None = Field(default=None, ge=_I64[0], le=_I64[1])
    """When it was last spent; absent while it never was."""
    last_ip: str | None = None
    """The address it was last spent from."""


class _Approved(Model):
    """`POST /device/{user_code}/approve`'s answer."""

    model_config = ConfigDict(strict=True)

    subject: str


class _Username(Model):
    """`GET /username`'s and `PUT /username`'s answer."""

    model_config = ConfigDict(strict=True)

    username: str


class Subjects(Model):
    """`GET /subjects`' answer."""

    model_config = ConfigDict(strict=True)

    subjects: list[Subject]


class RefreshTokens(Model):
    """`GET /subjects/{name}/refresh-tokens`' answer."""

    model_config = ConfigDict(strict=True)

    refresh_tokens: list[RefreshToken]


_ESCAPED = frozenset(b' "#<>?`{}%/\\')
"""The printable bytes the Rust's `url` escapes in a special URL's path
segment; every control byte and every byte past ASCII is escaped too."""


def _segment(segment: str) -> str:
    """`segment` as one part of a path, as the Rust's
    `path_segments_mut().extend` writes it."""
    return "".join(f"%{byte:02X}" if byte < 0x20 or byte >= 0x7F or byte in _ESCAPED else chr(byte) for byte in segment.encode("utf-8"))


def url_of(service: str, segments: list[str]) -> str:
    """`service` with `segments` appended to its path, each one part
    (`.` and `..` passed over, as the Rust's `url` passes them over);
    `address` where it is no URL a request can be made to."""
    try:
        url = urlsplit(service)
    except ValueError:
        raise AccountError("address", address=service) from None
    path = url.path or "/"
    if not url.scheme or not url.netloc or not path.startswith("/"):
        raise AccountError("address", address=service)
    base = path[:-1] if path.endswith("/") else path
    added = [_segment(segment) for segment in segments if segment not in (".", "..")]
    return urlunsplit((url.scheme, url.netloc, "/".join([base, *added]), url.query, url.fragment))


def _read(kind: type[T], url: str, status: int, body: bytes) -> T:
    """The body of a success, read as `kind`; one that is not is
    `answer`."""
    try:
        return kind.model_validate_json(body)
    except ValidationError:
        raise AccountError("answer", url=url, status=status, body=text(body)) from None


async def request(http: httpx.AsyncClient, service: str, issuer: Issuer, token: str, method: str, segments: list[str], json_body: Any = None) -> tuple[str, int, bytes]:
    """One request of `identity.diverge.network`, at `service`, as the
    account `token` is, with `json_body` as its body where there is one:
    the URL asked, the status, and the body of a success. The rules:

    1. **The path** is `segments`, each one part: what a caller gives --
       a user code, a name, an id -- is escaped as a part, so none of it
       can name another route.
    2. **As the account.** `Authorization: Bearer` carries `token`, and
       `ISSUER_HEADER` names the issuer it is from.
    3. **A refusal** is any status that is no success, read as
       `identity.diverge.network` writes every one,
       `{"error","error_description"}`: `service`. A body that is not
       that is `answer`.
    4. **Nowhere else.** No redirect is followed, so the token goes to
       the address asked and to no other.
    """
    # Rule 1.
    url = url_of(service, segments)
    # Rule 2.
    headers = {"authorization": f"Bearer {token}", ISSUER_HEADER: issuer.name, "accept": "application/json"}
    body: bytes | None = None
    if json_body is not None:
        headers["content-type"] = "application/json"
        body = json.dumps(json_body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    response = await ask(http, method, url, headers=headers, body=body)
    status = response.status_code
    answered = response.content
    if success(status):
        return url, status, answered
    # Rule 3.
    try:
        refusal: Any = json_of(answered)
    except ValueError:
        refusal = None
    code: Any = refusal.get("error") if isinstance(refusal, dict) else None  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    if isinstance(code, str):
        description: Any = refusal.get("error_description")  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType, reportOptionalMemberAccess]
        raise AccountError("service", status=status, code=code, description=description if isinstance(description, str) else None)
    raise AccountError("answer", url=url, status=status, body=text(answered))


async def approve(http: httpx.AsyncClient, service: str, issuer: Issuer, token: str, user_code: str, name: str) -> str:
    """Approve the device's login whose user code is `user_code`, as the
    subject named `name` of the account `token` is -- a token of
    `issuer`'s, the one `identity.diverge.network` takes, see
    `Issuer.presents` -- at `service`, where `identity.diverge.network`
    is: `POST /device/{user_code}/approve`. The answer is the subject the
    device is signed in as, whole. A code that is no waiting login's is
    `service`, `404 not_found`.

    The token is the caller's to have: from this module's own files, by
    `Accounts.approve`, or from a store of its own.

    Approving a code signs its device in as the subject, whoever's
    device it is: this is for a code the caller began itself, a moment
    before, and for no other.
    """
    url, status, body = await request(http, service, issuer, token, "POST", ["device", user_code, "approve"], {"name": name})
    return _read(_Approved, url, status, body).subject


async def username(http: httpx.AsyncClient, service: str, issuer: Issuer, token: str) -> str | None:
    """The username of the account `token` is, at `service`:
    `GET /username`. `None` where the account has set none."""
    try:
        url, status, body = await request(http, service, issuer, token, "GET", ["username"])
    except AccountError as error:
        if error.kind == "service" and error.status == 404:
            return None
        raise
    return _read(_Username, url, status, body).username


async def set_username(http: httpx.AsyncClient, service: str, issuer: Issuer, token: str, username: str) -> str:
    """Set the username of the account `token` is, at `service`:
    `PUT /username`. A username is set once, and is the first part of
    every subject of the account's from then on. One the account has
    already is `service`, `409 username_set`; one that is another's,
    `409 username_taken`; one that may be none, `400 invalid_request`.
    The answer is the username, as it was set."""
    url, status, body = await request(http, service, issuer, token, "PUT", ["username"], {"username": username})
    return _read(_Username, url, status, body).username


async def username_taken(http: httpx.AsyncClient, service: str, username: str) -> bool:
    """Whether `username` is some account's, at `service`:
    `GET /usernames/{username}`, which anyone may ask, so no token is
    sent. It says whether, and never whose."""
    url = url_of(service, ["usernames", username])
    response = await ask(http, "GET", url, headers={"accept": "application/json"})
    match response.status_code:
        case 204:
            return True
        case 404:
            return False
        case status:
            raise AccountError("answer", url=url, status=status, body=text(response.content))


def read_answer(kind: type[T], asked: tuple[str, int, bytes]) -> T:
    """A body of `identity.diverge.network`'s, read as `kind`."""
    return _read(kind, *asked)
