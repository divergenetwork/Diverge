"""What a caller holds of an image it asked a provider to run."""

from __future__ import annotations

from collections.abc import AsyncIterable
from dataclasses import dataclass
from typing import Protocol

from diverge_sdk.shared.containers.oci.prove.request import request as prove_request
from diverge_sdk.shared.containers.request.image import Image

__all__ = ["Manifest", "OciStore"]


@dataclass(frozen=True, slots=True)
class Manifest:
    """A manifest, as the store holds it: its media type and its bytes."""

    media_type: str
    """The manifest's media type, as the registry would have said it."""
    body: bytes
    """The manifest, verbatim."""


class OciStore(Protocol):
    """A store of manifests and blobs indexed by digest: what an image is
    once it has been saved anywhere, and what a caller has when it holds
    an image it asks a provider to run.

    Every method receives the image it is asked about. A provider that
    would take a run's image from the caller asks first whether the
    caller holds it (naming the run's own `Image`, its digest and its
    references) then runs the registry its runtime pulls from and asks
    the caller by digest for whatever that registry's store does not
    hold, and last asks the caller to prove it holds the image, over
    `shared.containers.oci`. An `images.push` asks the same, less the
    first question. A manifest or a blob is asked by digest alone on the
    wire; the image it belongs to is the run's, or the push's, and the
    executor hands it over beside the digest.

    The caller needs no HTTP at all: it answers a manifest whole and a
    blob as a stream, and answers nothing for a digest it does not hold,
    which the executor sends as the empty finish, the wire's "could not
    serve". There is no error vocabulary on this exchange; a store that
    cannot read what it holds answers as if it did not. A caller that
    holds no image at all answers `None` to everything, and a provider
    that can get the image elsewhere runs it all the same.

    A caller need not hold the bytes itself: one whose image another
    provider can supply (from the caller's Store there, or from a
    registry that provider is configured with) answers from an
    `images.read` scope it holds there for the image, answered held: the
    manifests, the blobs and the proof all on that one scope. The
    provider asking never learns the difference."""

    async def holds(self, image: Image) -> str | None:
        """Whether `image` is held (its manifest under its digest) and the
        repository path it is held under, which the provider's registry
        serves it as; `None` for one not held."""
        ...

    async def manifest(self, image: Image, digest: str) -> Manifest | None:
        """The manifest under `digest`, of `image` (the run's or the
        push's) or `None` for one not held."""
        ...

    async def blob(self, image: Image, digest: str) -> AsyncIterable[bytes] | None:
        """The blob under `digest`, of `image` (the run's or the push's)
        as its pieces in order, or `None` for one not held. Piece sizes
        are the store's; the executor re-splits at `CHUNK_SIZE`: the
        Rust's associated `Blob` stream."""
        ...

    async def prove(self, image: Image, request: prove_request.Request) -> bytes | None:
        """The proof that `image` (the run's or the push's) is held:
        `SHA-256(nonce || D)` over it (with the request's `platform`, the
        manifest in it meant, when its digest names an index) exactly as
        `shared.containers.oci.prove` defines `D`; its `Prover` computes
        it. Exactly 32 bytes; `None` for an image not held whole. A
        caller whose image another provider can supply answers from the
        `images.read` scope it holds there, with the same request, and
        moves no byte of it."""
        ...
