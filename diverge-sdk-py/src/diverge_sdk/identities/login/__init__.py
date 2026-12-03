"""Signing an identity in: OAuth's device authorization grant, and
nothing else.

`Identities.login` reads the issuer's discovery document and asks it
for a device code; the `Pending` it answers carries the user code that
is approved at the issuer, and `Pending.wait` polls until it has been
decided -- see the rules of `identities`, rule 6.
"""

from .pending import *
