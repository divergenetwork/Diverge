"""The list response: a compartment added, changed or removed, the word
that the list is whole, forbidden, or a failure.

`Frame` is what a response frame holds; `Listed` is what one
compartment is."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .listed import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
