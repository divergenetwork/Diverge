"""Every identity."""

from __future__ import annotations

import os

from . import _files
from ._encode import decode
from .error import IdentityError
from .identities import Identities
from .name import Name

__all__: list[str] = []


async def list_names(identities: Identities) -> list[Name]:
    """Every identity, by issuer and then subject, as the folders and
    the files are named: a folder or a `.json` file whose name the
    encoding did not make is passed over, and so are the locks and the
    staging files. An entry of the identities' folder that is no folder
    fails the listing, as the Rust's does. No token is read."""
    names: list[Name] = []
    for issuer in await _entries(identities.folder):
        for file in await _entries(os.path.join(identities.folder, issuer)):
            if not file.endswith(".json"):
                continue
            stem = file[: -len(".json")]
            if stem.startswith("."):
                continue
            decoded_issuer, decoded_subject = decode(issuer), decode(stem)
            if decoded_issuer is not None and decoded_subject is not None:
                names.append(Name(decoded_issuer, decoded_subject))
    names.sort()
    return names


async def _entries(folder: str) -> list[str]:
    """Every entry of `folder`, by name; none where the folder is
    absent."""
    try:
        found = await _files.entries(folder)
    except OSError as error:
        raise IdentityError("io", path=folder, cause=error) from error
    return found if found is not None else []
