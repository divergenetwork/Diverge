"""The list response: an event added or changed, the word that the
list is whole, forbidden, or a failure.

`Frame` is what a response frame holds - one
`Event` as it comes to
be listed or its count changes, the word, forbidden, or a failure.
What one event is, is the family's: see
`events`."""


from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
