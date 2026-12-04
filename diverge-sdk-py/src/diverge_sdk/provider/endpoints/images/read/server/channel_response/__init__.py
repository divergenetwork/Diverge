"""What the provider answers on each channel a caller opens on a held
read scope."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        icon_512 as icon_512,
        icon_64 as icon_64,
        icon_svg as icon_svg,
        info as info,
        oci_blob as oci_blob,
        oci_manifest as oci_manifest,
        oci_prove as oci_prove,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("icon_512", "icon_64", "icon_svg", "info", "oci_blob", "oci_manifest", "oci_prove"))
