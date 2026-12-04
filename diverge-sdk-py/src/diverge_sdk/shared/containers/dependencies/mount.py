"""One file, or one directory, of the agent container served live into
the tool container: an agent mount."""

from __future__ import annotations

from diverge_sdk._model import Model

__all__ = ["Mount"]


class Mount(Model):
    """A path of the agent container, mounted at a path of the tool
    container over FUSE: source before destination, the order a mount
    reads in everywhere else. Which of the two it is (a file or a
    directory) is which of the `Template`'s two agent lists it is on,
    `agent_fuse_file_mounts` or `agent_fuse_directory_mounts`. A mount
    of a provider's volume is another thing, and is on the lists without
    `agent_`.

    The caller serves the agent container's path live (a
    `containers::fuse_serve` of it, or of the directory holding a file)
    and makes the mount in the tool container as a FUSE mount answered
    from that FUSE serve, so every read, write, listing, removal, rename
    and new directory the tool makes is one ask answered from the
    agent's own filesystem, where the agent sees it at once. Nothing is
    copied: the two containers share the path for as long as both
    run."""

    agent_path: list[str]
    """Where it is in the agent container, as path components from the
    agent container's root. No component is empty, `.` or `..`, and the
    path is not the root: a file on the file list, a directory on the
    directory list."""
    tool_path: list[str]
    """Where it appears in the tool container, as path components from
    the tool container's root, under the rules a `Container` states for
    its mounts: not the root, no other mount's, inside no other mount's,
    and no other mount's inside it."""
