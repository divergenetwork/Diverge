"""Whether the caller holds an image, its manifest and blobs, and the
proof that it holds it, from the caller's store."""

from __future__ import annotations

from diverge_sdk.provider.client.oci_store import OciStore
from diverge_sdk.shared.containers.oci.blob.response import frame as blob_response
from diverge_sdk.shared.containers.oci.has.response import frame as has_response
from diverge_sdk.shared.containers.oci.manifest.response import frame as manifest_response
from diverge_sdk.shared.containers.oci.prove.request import request as prove_request
from diverge_sdk.shared.containers.oci.prove.response import frame as prove_response
from diverge_sdk.shared.containers.request.image import Image
from diverge_sdk.wire.client.handle import Handle

from ..encoders import encoded
from .send import finish, respond, respond_pieces

__all__ = ["has", "manifest", "prove", "blob"]


async def has(handle: Handle, scope: int, channel: int, image: Image, store: OciStore) -> None:
    """One frame (not held, or held under a name) then the finish.
    `image` is the one the ask names."""
    name = await store.holds(image)
    await respond(handle, scope, channel, encoded(has_response.encode, has_response.Frame(name=name)))
    await finish(handle, scope, channel)


async def manifest(handle: Handle, scope: int, channel: int, image: Image, digest: str, store: OciStore) -> None:
    """One frame (the manifest's media type and bytes) then the finish;
    the empty finish for a digest the store does not hold. `image` is the
    scope's own: the run's, or the push's."""
    held = await store.manifest(image, digest)
    if held is not None:
        frame = manifest_response.Frame(media_type=held.media_type, body=held.body)
        await respond(handle, scope, channel, encoded(manifest_response.encode, frame))
    await finish(handle, scope, channel)


async def prove(
    handle: Handle, scope: int, channel: int, image: Image, request: prove_request.Request, store: OciStore
) -> None:
    """One frame (the 32 bytes of the proof) then the finish; the empty
    finish for an image the store does not hold. `image` is the scope's
    own: the run's, or the push's. A proof of any other length is no
    proof, and stops the answer."""
    proof = await store.prove(image, request)
    if proof is not None:
        await respond(handle, scope, channel, encoded(prove_response.encode, proof))
    await finish(handle, scope, channel)


async def blob(handle: Handle, scope: int, channel: int, image: Image, digest: str, store: OciStore) -> None:
    """The blob's pieces, each split at the chunk size, then the finish;
    the empty finish for a digest the store does not hold. `image` is the
    scope's own: the run's, or the push's."""
    pieces = await store.blob(image, digest)
    if pieces is not None:
        async for piece in pieces:
            await respond_pieces(handle, scope, channel, piece, lambda body: encoded(blob_response.encode, body))
    await finish(handle, scope, channel)
