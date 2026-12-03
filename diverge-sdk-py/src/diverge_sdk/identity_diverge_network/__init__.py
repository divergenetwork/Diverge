"""The host's accounts at `identity.diverge.network`: one file each,
signed in at the issuer of its own tokens, and what each may ask of
`identity.diverge.network` as itself -- the Rust SDK's
`identity_diverge_network`, on the same files.

`identity.diverge.network` is Diverge's own OpenID Connect provider.
Every subject there is `<username>.<name>`: the username of its owner,
and a name of the owner's choosing. An **account** is that owner -- one
user of who issued its own sign-in, `github` or `google`, written
`<issuer>.<id>` -- which sets its username there once, before its first
subject, and never changes it. What proves an account to
`identity.diverge.network` is its issuer's own token, which this module
signs in for and keeps:

    <root>/identity.diverge.network/
      github.12345.json        the account, by issuer and id
      github.12345.lock        its lock

"Issuer" here is always the account's -- GitHub, Google -- and never
`identity.diverge.network` itself.

The rules, the Rust's:

1. **The issuers are a table** -- see `ISSUERS`. Everything this module
   does for an issuer is read off its entry.
2. **Signed in by a device code.** `Accounts.login` is OAuth's device
   authorization grant, RFC 8628, at the issuer, as the client
   `identity.diverge.network` is there; `Pending.wait` polls until a
   person approves the code (`denied`, `expired` otherwise).
3. **Whose it is, learned after**, from what the issuer says of the
   tokens it answered, so an account's file is written once the login
   ends, and is named by what it found.
4. **Replacing.** A login as a user already signed in replaces that
   account's file.
5. **Owner-only.** The folder is made `0700` and the files `0600` on
   Unix; on Windows they take the user profile's ACL. A file is written
   whole to a staging file beside it and renamed over it.
6. **Turns.** Every reader and writer of an account's tokens takes its
   `.lock` first, with `file_lock.wait_exclusive` -- the operating
   system's own lock, the one the Rust programs take -- and lets it go
   as soon as it has a token good to use, before the request the token
   is for. `Accounts.list` reads names and no file, and takes no lock.
7. **A token, good now** -- `Accounts.token`, the one way a token is
   had from a file; an expired one is renewed under the lock, and an
   account its issuer no longer answers for is `signed_out`.
8. **No token is answered** by the `Accounts`' requests.
9. **A store of one's own.** A program that keeps its accounts
   elsewhere holds each account's `Tokens` itself, keeps them good with
   `Tokens.good` and `Tokens.renew` under its store's own lock, signs
   one in with `begin` and `Device.wait`, reads what its issuer says of
   it with `info`, and asks with the free functions of `service`.

No token is ever printed or logged here.
"""

from .account import *
from .accounts import *
from .error import *
from .info import *
from .issuer import *
from .login import *
from .pending import *
from .service import *
from .subject import *
from .tokens import *
