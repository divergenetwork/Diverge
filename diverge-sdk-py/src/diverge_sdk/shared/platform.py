"""A platform an image is for, as a string."""

from __future__ import annotations

import re
from typing import Annotated

from pydantic import AfterValidator, StrictStr

__all__ = ["of", "valid", "some", "Some"]

_PART = re.compile(r"[a-z0-9._-]+")


def of(os: str, architecture: str, variant: str | None = None) -> str:
    """The platform an OCI index entry, or an image's own config,
    states, as the one string everything here names a platform by. The
    rules:

    1. **`os/architecture`**, the two as the manifest states them, with
       one slash between: `linux/amd64`, `linux/arm64`.
    2. **`/variant` after, where there is one**: `linux/arm/v7`. A
       platform with no variant, or an empty one, has no third part.
    3. **As stated, and compared whole.** Nothing is normalized:
       `linux/arm64` and `linux/arm64/v8` are two platforms, because
       two manifests said two things."""
    return f"{os}/{architecture}/{variant}" if variant else f"{os}/{architecture}"


def valid(platform: str) -> bool:
    """Whether `platform` is a platform string a request may carry: two
    parts or three, each one or more of lowercase letters, digits, `.`,
    `_` and `-`. What a manifest states is not held to this (a listing
    reports whatever a manifest said) but what a caller asks for is, so
    that a platform asked for is one a manifest could state."""
    parts = platform.split("/")
    return len(parts) in (2, 3) and all(_PART.fullmatch(part) is not None for part in parts)


def some(platforms: list[str]) -> list[str]:
    """A list of platforms that names at least one, for a member that is
    required to (the member typed `Some`). An empty list does not
    validate, and neither does one naming a platform twice or one that
    is not `valid`: a list of the platforms asked for, or held out,
    says each once."""
    if not platforms:
        raise ValueError("no platform is named: at least one is required")
    for index, platform in enumerate(platforms):
        if not valid(platform):
            raise ValueError(f"`{platform}` is not a platform: `os/architecture`, or `os/architecture/variant`")
        if platform in platforms[:index]:
            raise ValueError(f"the platform `{platform}` is named twice")
    return platforms


Some = Annotated[list[StrictStr], AfterValidator(some)]
"""A member that names at least one platform, each once, each `valid`."""
