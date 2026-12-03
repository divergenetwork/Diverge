"""An account's file."""

from __future__ import annotations

import os
from dataclasses import dataclass

from pydantic import ConfigDict, Field, ValidationError

from diverge_sdk._model import Model
from diverge_sdk.identities import _files  # pyright: ignore[reportPrivateUsage]

from .account import Account
from .error import AccountError
from .tokens import Tokens

__all__: list[str] = []

_I64 = (-(1 << 63), (1 << 63) - 1)


class Record(Model):
    """Everything an account's file holds: who it is, and what its
    issuer answered its login, and every renewal since, with -- the
    Rust's `Record`, its `Tokens` flattened beside the two, in its
    order, an absent value written `null`. No type outside this module
    has it, and its repr shows no token."""

    model_config = ConfigDict(strict=True)

    issuer: str
    """The issuer's name."""
    id: str
    """The user's id at the issuer."""
    access_token: str | None = Field(default=None, repr=False)
    access_expires: int | None = Field(default=None, ge=_I64[0], le=_I64[1])
    refresh_token: str | None = Field(default=None, repr=False)
    id_token: str | None = Field(default=None, repr=False)

    @staticmethod
    def of(account: Account, tokens: Tokens) -> Record:
        """The record of `account`, holding `tokens`."""
        return Record(issuer=account.issuer, id=account.id, **tokens.model_dump())

    def tokens(self) -> Tokens:
        """The tokens it holds."""
        return Tokens(access_token=self.access_token, access_expires=self.access_expires, refresh_token=self.refresh_token, id_token=self.id_token)


@dataclass(frozen=True)
class Paths:
    """The files of one account."""

    record: str
    """The account: `<issuer>.<id>.json`."""
    lock: str
    """Its lock: `<issuer>.<id>.lock`."""
    staging: str
    """Where a write is staged before it is renamed over the record:
    `.<issuer>.<id>.json.writing`."""


def paths(folder: str, account: Account) -> Paths:
    """The files of `account`, under the accounts' folder `folder`."""
    return Paths(
        record=os.path.join(folder, f"{account}.json"),
        lock=os.path.join(folder, f"{account}.lock"),
        staging=os.path.join(folder, f".{account}.json.writing"),
    )


async def read(paths: Paths) -> Record | None:
    """The record at `paths`, or `None` where there is no such file. The
    caller holds the lock."""
    try:
        data = await _files.read(paths.record)
    except OSError as error:
        raise AccountError("io", path=paths.record, cause=error) from error
    if data is None:
        return None
    try:
        return Record.model_validate_json(data)
    except ValidationError as error:
        raise AccountError("json", cause=error) from None


async def write(paths: Paths, record: Record) -> None:
    """Write `record` at `paths`: whole, to the staging file -- made
    owner-only -- and renamed over the record, so a reader finds the old
    file or the new one and never a part of either. The caller holds the
    lock."""
    await _files.write_whole(paths.staging, paths.record, _files.pretty(record.model_dump()), lambda path, error: AccountError("io", path=path, cause=error))
