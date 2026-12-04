"""Volumes: what a provider will let a caller look at, and the whole life
of one.

`list` says which volumes exist, and keeps saying as they come and go;
`stat` names one and says how much of it is used and what is in it;
`read` takes one file out of one, `write` puts one in, and
`filetree` says what one holds, once; `fuse_serve` holds one mounted,
answers a FUSE mount's asks from it and streams its tree as served;
`create_capacity` says how large a volume may be made and `create`
makes one; `edit_capacity` says how far one may grow and `edit`
changes how much it reserves, its `Mode`, or both; and `delete`
destroys it. Every one of them but `create` and `create_capacity`
names a volume rather than describing one: a caller can only ask for
what it was offered.

# Many mounters, or one editor

Who may hold a volume at once is its `Mode`, as far as the provider's
`info` capability for the mode goes: an ephemeral or a read-only
volume may be mounted in any number of containers and served on any
number of `fuse_serve` scopes at once; a persistent volume may be
mounted in any number of containers but served on one `fuse_serve`
scope at a time, and never beside a running container. Whatever the
mode, nothing examines, reads, writes, walks, resizes or deletes a
volume while anything holds it. On the server half that is one hold per
volume with two kinds: shared, taken by a run for its life and by a
`fuse_serve` for its scope's, and exclusive, taken by a `stat`, a
`read`, a `write`, a `filetree`, an `edit` or a `delete` for its
duration. A hold that cannot be taken is answered by the endpoint's own
variant, which says what holds the volume: a running container
(`mounted`), a FUSE serve (`fuse_served`) or another operation
(`held`); `refusal` is what a handler answers for what no endpoint
has a frame of its own for.

# Volumes rather than paths

A volume is a directory a provider has DECIDED to offer, under a name.
That is the whole access model: a caller never states a host path. It
names something it was given and descends from there (`names` is the
rule every path answers to), and `..` is just a name in a component
list rather than an instruction. A `VolumeMount` names one of these, so
what a caller can name and what it can mount are one list.

# Who chose the name

A provider, for a volume it offers on its own; the caller, for one it
asked `create` for. Nothing downstream can tell which.

# They outlive everything

A volume is the only thing in this specification that persists: it
survives the scope that created it, every connection the caller holds,
and every container that ever mounted it. Only `delete` ends one."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .mode import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        create as create,
        create_capacity as create_capacity,
        delete as delete,
        edit as edit,
        edit_capacity as edit_capacity,
        filetree as filetree,
        list as list,
        read as read,
        fuse_serve as fuse_serve,
        stat as stat,
        write as write,
        names as names,
        refusal as refusal,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("create", "create_capacity", "delete", "edit", "edit_capacity", "filetree", "list", "read", "fuse_serve", "stat", "write", "names", "refusal"))
