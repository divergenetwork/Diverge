"""Whether a provider can supply an image, and, where it can, everything
read of it: the run's OCI asks the other way round, and the image's own
document and icons.

The scope's request is the question: an `Image` (its digest, and the
references under which its bytes may be fetched), the same value a run
names its image by and the same request the provider sends a caller in
`oci.has`. The first response answers it. Where the answer is held, the
scope stays open, and the caller asks on channels what a run's provider
asks of its caller: a manifest by digest, a blob by digest, in pieces,
and the proof over the image; and the image's `/.diverge/DIVERGE.md`
and its three icons, read out of the held image without running it.

1. **The caller's Store first**, then **a registry it is configured
   with**, named by one of the image's references; **never another's**.
2. **Otherwise not found**, which says nothing about why.
3. **Unsupported** only from a provider with neither a Store nor any
   registry.
4. **Exactly one answer, first**: `held`, `not_found`, `unsupported`
   or `error`; after any but `held` the finish follows at once.
5. **One image, and only what it reaches**: a digest outside the
   image's reach gets the empty finish; the proof is over the scope's
   image, under the ask's platform and nonce.
6. **The caller ends it**: after `held`, nothing more is sent on the
   main stream until the finish, which follows the caller's cancel, the
   caller gone, or the caller reading no more.

A held is not a promise: an ask the provider can no longer answer gets
the empty finish. Split by who SENDS: the request, the channels and the
executor are in `client`; the answers in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
