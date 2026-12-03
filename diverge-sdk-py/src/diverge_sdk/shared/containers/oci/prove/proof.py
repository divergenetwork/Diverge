"""Computing a proof: the one function both ends use."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable

__all__ = ["Prover", "proof"]


class Prover:
    """The proof as it is computed, part by part: `SHA-256(nonce || D)`,
    with `D` handed over in pieces, in order (see `prove` for what `D`
    is and the order of its parts).

    Pieces are concatenated with no separator, so how the bytes are
    split between calls to `update` changes nothing: a blob streamed in
    chunks proves the same as the blob whole."""

    __slots__ = ("_hasher",)

    def __init__(self, nonce: bytes) -> None:
        """A proof keyed by `nonce`, 32 bytes, with nothing of `D` in it
        yet."""
        if len(nonce) != 32:
            raise ValueError(f"a nonce is 32 bytes, not {len(nonce)}")
        self._hasher = hashlib.sha256(nonce)

    @staticmethod
    def new(nonce: bytes) -> Prover:
        """A proof keyed by `nonce`: the constructor, by the Rust's name."""
        return Prover(nonce)

    def update(self, data: bytes) -> None:
        """The next bytes of `D`."""
        self._hasher.update(data)

    def finish(self) -> bytes:
        """The proof: the 32 bytes of the digest."""
        return self._hasher.digest()


def proof(nonce: bytes, parts: Iterable[bytes]) -> bytes:
    """The proof over `parts`, in order: the manifest, the platform
    manifest when there is an index, the config, then each layer."""
    prover = Prover(nonce)
    for part in parts:
        prover.update(part)
    return prover.finish()
