"""The body: the messages, each the one `Message` an enqueue carries on the
provider's wire, named here too."""

from diverge_sdk._lazy import submodules

from diverge_sdk.shared.containers.enqueue.request.message import Message as Message

from .request import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
