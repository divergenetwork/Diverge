"""A login waiting for a person, for an account kept in a file."""

from __future__ import annotations

from typing import TYPE_CHECKING

from diverge_sdk import file_lock

from ._record import Record, write
from .account import Account
from .error import AccountError
from .login import Device

if TYPE_CHECKING:
    from .accounts import Accounts

__all__ = ["Pending"]


class Pending:
    """A login begun for the `Accounts`: what to show the person, and the
    `Device` the wait is on. It holds no lock: whose account it is, is
    not known until the login ends."""

    __slots__ = ("user_code", "verification_uri", "verification_uri_complete", "expires_in", "_accounts", "_device")

    user_code: str
    """The code the person enters."""
    verification_uri: str
    """Where the person enters it: the issuer's own page."""
    verification_uri_complete: str | None
    """Where the person need not enter it: the page with the code in it,
    where the issuer gives one."""
    expires_in: int
    """The seconds the code is good for."""

    def __init__(self, accounts: Accounts, device: Device) -> None:
        """Made by `Accounts.login`."""
        self.user_code = device.user_code
        self.verification_uri = device.verification_uri
        self.verification_uri_complete = device.verification_uri_complete
        self.expires_in = device.expires_in
        self._accounts = accounts
        self._device = device

    async def wait(self) -> Account:
        """Wait for the person to decide -- see `Device.wait` -- and
        write the account an approval is, replacing one already there:
        under its lock -- see the rules, rule 6 -- taken here, once the
        account is known, and let go once the file is written. The
        answer is the account. Any other ending writes nothing."""
        issuer = self._device.issuer()
        id, tokens = await self._device.wait(self._accounts.http)
        account = Account(issuer.name, id)
        files = self._accounts.paths(account)
        try:
            held = await file_lock.wait_exclusive(files.lock)
        except file_lock.LockError as error:
            raise AccountError("lock", cause=error) from error
        try:
            await write(files, Record.of(account, tokens))
        finally:
            held.release()
        return account

    def __repr__(self) -> str:
        return f"Pending({self._device!r})"
