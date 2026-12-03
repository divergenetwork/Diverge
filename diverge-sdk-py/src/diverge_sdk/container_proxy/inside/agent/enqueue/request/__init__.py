"""The body: the messages, joined.

The provider protocol's enqueue carries the same: a batch of `Message`s,
in order. This is what the proxy makes of the batches it holds: every
message of every one, in order, each under its key, the same
`{"key": "...", "content": [...]}` pairs a `run` carries."""

from diverge_sdk._lazy import submodules

from .request import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
