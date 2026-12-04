"""Asking the provider for the base URL of the caller's identity.

A connector opens the scope with the tag and nothing else. The provider
answers exactly one response, and the finish follows it: `url`, the
base URL of the identity the connection is authorized under, or
`unsupported`, when the provider does not expose. The rules:

1. **Answered whatever is exposed.** The base URL is answered whether or
   not the identity has an exposure open.
2. **The same for the identity.** Every URL the provider answers one
   identity is the same string, on every connection, for as long as the
   provider runs.
3. **No trailing slash.** The base URL does not end with `/`. The URL
   of an exposure is the base URL, `/`, and the exposure's `path`.

Split by who SENDS: `client` is the connector's traffic, `server` the
provider's."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
