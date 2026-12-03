"""Merge request data: the provider, the images and the platforms taken
of each, and what the image made is kept as."""

from diverge_sdk._lazy import submodules

from diverge_sdk.daemon.endpoints.images.publish.client.request.part import Part as Part

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
