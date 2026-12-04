"""Copying a file or a directory out of a tool's container into an
agent, a tool, a dependency tool or a volume, without the client in
between.

A client names a tool, a path in it, and a
`daemon.transfer.Destination`; the daemon copies what is at the path (a
file, or every file under a directory) to the destination on its own
connections, and answers once that it landed, that no tool is the one named or
nothing is at the path, that the destination names an agent, a tool, a
dependency tool or a volume that is none, that a volume at either end is
held, forbidden, or that it failed, and the scope finishes. The bytes
never reach the client. What lands where is the destination's to say.
A created tool's container that is not running is started for the
operation and held up until it finishes, when its idle time begins;
one the daemon has running anyway (an attached agent active) is used as
it runs. Nothing else about the tool changes. A connected tool's files
are on the other daemon, and no request here finds one. An agent or a created tool the destination names that is
not running is started and held the same way.

Split by who SENDS, as everywhere else: the question is in `client`,
the answer in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('client', 'server', ))
