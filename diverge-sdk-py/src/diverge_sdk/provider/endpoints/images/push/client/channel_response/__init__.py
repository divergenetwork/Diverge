"""What a client answers on the channels the provider opens on a push:
the manifest, a blob's pieces, the proof."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        oci_blob as oci_blob,
        oci_manifest as oci_manifest,
        oci_prove as oci_prove,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("oci_blob", "oci_manifest", "oci_prove"))
