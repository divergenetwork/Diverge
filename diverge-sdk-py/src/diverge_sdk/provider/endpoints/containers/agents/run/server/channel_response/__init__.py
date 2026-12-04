"""The answers a provider sends on the channels a caller opened.

`filetree` is the container's tree, `read` a file's bytes, `write_path`
whether one landed, `transfer` whether one landed in another container,
`fuse_mount` whether one more mount asked for while the container runs
is made, `postgres` what the container wrote on a database connection,
`daemon` what its program sent on a daemon connection, `exec` a
command's stream. `enqueue` is the fate of what a caller sent the agent:
the family's own, an alias of the shape `shared.containers` defines.
What the agent says is not here: it rides the scope's own main stream,
`response`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        daemon as daemon,
        enqueue as enqueue,
        exec as exec,
        filetree as filetree,
        fuse_mount as fuse_mount,
        postgres as postgres,
        read as read,
        transfer as transfer,
        write_path as write_path,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(
        __name__,
        ("daemon", "enqueue", "exec", "filetree", "fuse_mount", "postgres", "read", "transfer", "write_path"),
    )
