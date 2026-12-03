"""The tool as a patch sees it."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Strict
from diverge_sdk.daemon.endpoints.agents.create.client.request.fuse_mount import FuseMount
from diverge_sdk.daemon.endpoints.agents.create.client.request.volume_mount import VolumeMount
from diverge_sdk.daemon.expose.expose import Expose
from diverge_sdk.shared.identity import Identity

__all__ = ["Editable"]


class Editable(Strict):
    """The members of a tool an edit may change, as one JSON document:
    what a patch is applied to, and what its result must be again: every
    member present, a member the patch takes away read as absent or empty,
    and no member this type does not have.

    The tool's own, and nothing of its template: every member here is what
    the tool's create named beside its template, as `daemon.create.Inner`
    states it. The template's provider and the template's mounts are not
    in this document, and no patch reaches them: an edit adds to what the
    template says, and takes away only what the tool added. The template,
    the index, who made the tool and when are not here: none of them
    changes after the create."""

    name: str | None = None
    """The name, unique across the daemon's standalone and connected tools
    together; another's is the edit's `in_use`. `None`, the tool has no
    name, and is reached once and for all only."""
    provider: Identity | None = None
    """The tool's own provider, where its template names none. `None`, it
    has none, and the daemon chooses a provider at each start. A result
    that names one, the template naming one, is the edit's error. A result
    whose provider differs, the tool's container running, is answered
    `active`."""
    volume_mounts: list[VolumeMount] = Field(default_factory=list[VolumeMount])
    """Volumes of the provider in effect (the template's, or this
    document's) as the tool is to mount them after its template's own: see
    `VolumeMount`. Ordered, and applied in order; no mount's path, in any
    list, is a prefix of another's. With no provider in effect, an entry
    is the edit's error; so is one naming a volume the provider in effect
    does not list."""
    fuse_file_mounts: list[FuseMount] = Field(default_factory=list[FuseMount])
    """Files of providers' volumes served live across the daemon, mounted
    one each over FUSE after the template's own: see `FuseMount`."""
    fuse_directory_mounts: list[FuseMount] = Field(default_factory=list[FuseMount])
    """Directories of providers' volumes served live across the daemon,
    mounted one each over FUSE after the template's own: see
    `FuseMount`."""
    expose: list[Expose] = Field(default_factory=list[Expose])
    """What of the tool is reached at a public URL beside what its template
    exposes: see `daemon.expose`. A result that differs is taken whether
    the tool's container is running or not: an exposure is the record's,
    not the run's."""
