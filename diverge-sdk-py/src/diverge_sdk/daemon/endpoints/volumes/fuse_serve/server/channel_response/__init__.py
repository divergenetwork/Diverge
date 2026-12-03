"""What the daemon sends back on the channels a caller opens on its FUSE
serve scope: the provider's serve's own answers, one module per kind,
as the provider answered them. The cancel is answered with a bare
finish.

Re-exported whole rather than aliased one by one: there are ten kinds,
each the provider's, and the path says where this scope's answers are
found."""

from diverge_sdk._lazy import submodules

__getattr__, __dir__ = submodules(__name__, ())
