"""The refusals the handlers answer on their own, without asking the
manager, and that no endpoint has a frame of its own for: a name the
caller has no volume by, a path that is not one of names, and a write
whose content did not arrive whole. A volume that something holds is
every endpoint's own variant (`mounted`, `fuse_served` and `held` on
each, and the run's `VolumeHeld`, `VolumeMounted` and
`VolumeFuseServed`) and no error here."""

from __future__ import annotations

from collections.abc import Sequence

from diverge_sdk.shared.error import Error

__all__ = ["unknown", "path", "root", "unfinished", "content"]


def unknown(name: str) -> Error:
    """The error for a name the caller has no volume by.

    `{"kind":"volume","error":"no volume named `work`"}`"""
    return {"kind": "volume", "error": f"no volume named `{name}`"}


def path(components: Sequence[str]) -> Error:
    """The error for a path with a component that is not a name (empty,
    `.`, `..`, or holding a `/` or a NUL): what a read, a write and a
    filetree answer before looking, since a provider descends names and
    never resolves a path.

    `{"kind":"path","error":"`a/../b` is not a path of names"}`"""
    return {"kind": "path", "error": f"`{'/'.join(components)}` is not a path of names"}


def root() -> Error:
    """The error for an empty path where a file is named: a read and a
    write name a file, and the root is not one.

    `{"kind":"path","error":"the root is not a file"}`"""
    return {"kind": "path", "error": "the root is not a file"}


def unfinished() -> Error:
    """The error for a write's content channel that ended without its
    finish (the connection went first) so the content is not known to be
    whole, and the write is abandoned.

    `{"kind":"content","error":"the content ended before its finish"}`"""
    return {"kind": "content", "error": "the content ended before its finish"}


def content(error: object) -> Error:
    """The error for a frame on a write's content channel that will not
    decode: the write is abandoned. `error` is shown as its message.

    `{"kind":"content","error":"a content frame did not decode: ..."}`"""
    return {"kind": "content", "error": f"a content frame did not decode: {error}"}
